#!/usr/bin/env python3
"""Sample N rows at random (not in order) from any supported dataset.

Supported inputs (single file or directory):
  - Parquet (.parquet)       e.g. DeepORAN (13M rows)
  - CSV (.csv)               e.g. RCAEval RE1-OB (directory of 125 data.csv files)
  - JSON / JSONL (.json/.jsonl) including Prometheus query_range JSON
  - Excel (.xlsx)            e.g. HADES energy consumption workbook

Default sample size is 10,000 rows, configurable via -n / --num-rows.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import random
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _dedupe_headers(headers: list[str]) -> tuple[list[str], list[int]]:
    """Return unique header names and indices to keep (drops duplicate 'time' cols)."""
    seen: set[str] = set()
    kept_headers: list[str] = []
    kept_indices: list[int] = []
    for idx, raw_name in enumerate(headers):
        name = raw_name.strip()
        if not name:
            name = f"col_{idx}"
        if name in seen:
            continue
        seen.add(name)
        kept_headers.append(name)
        kept_indices.append(idx)
    return kept_headers, kept_indices


def _sample_records_in_memory(
    records: list[dict[str, Any]],
    num_rows: int,
    rng: random.Random,
    with_replacement: bool,
) -> list[dict[str, Any]]:
    total = len(records)
    if total == 0:
        return []
    if num_rows >= total:
        if with_replacement and num_rows > total:
            sampled = [records[rng.randrange(total)] for _ in range(num_rows)]
        else:
            if num_rows > total:
                print(
                    f"[INFO] Dataset has {total:,} rows (< requested {num_rows:,}); "
                    f"returning all {total:,} rows in random order.",
                    file=sys.stderr,
                )
            sampled = list(records)
            rng.shuffle(sampled)
        return sampled

    indices = rng.sample(range(total), num_rows)
    rng.shuffle(indices)
    return [records[i] for i in indices]


def _sample_parquet(
    files: list[Path],
    num_rows: int,
    rng: random.Random,
    with_replacement: bool,
) -> tuple[list[str], list[dict[str, Any]]]:
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise RuntimeError(
            "pyarrow is required to sample Parquet files. "
            "Run with datasets/processing_scripts/.venv/bin/python."
        ) from exc

    # Index every row group across all Parquet files without loading data
    rg_index: list[tuple[int, int, Path, int]] = []  # (cum_start, cum_end, path, rg_id)
    total_rows = 0
    columns: list[str] = []
    for path in files:
        pf = pq.ParquetFile(path)
        if not columns:
            columns = pf.schema_arrow.names
        for rg_id in range(pf.metadata.num_row_groups):
            rg_rows = pf.metadata.row_group(rg_id).num_rows
            rg_index.append((total_rows, total_rows + rg_rows, path, rg_id))
            total_rows += rg_rows

    if total_rows == 0:
        return columns, []

    if num_rows > total_rows and not with_replacement:
        print(
            f"[INFO] Parquet dataset has {total_rows:,} rows (< requested {num_rows:,}); "
            f"returning all {total_rows:,} rows in random order.",
            file=sys.stderr,
        )
        chosen_global = list(range(total_rows))
        rng.shuffle(chosen_global)
    elif with_replacement and num_rows > total_rows:
        chosen_global = [rng.randrange(total_rows) for _ in range(num_rows)]
    else:
        chosen_global = rng.sample(range(total_rows), num_rows)
        rng.shuffle(chosen_global)

    # Group chosen global indices by (path, rg_id) to read each needed row group once
    starts = [entry[0] for entry in rg_index]
    by_rg: dict[tuple[Path, int], list[tuple[int, int]]] = defaultdict(list)
    for out_pos, g_idx in enumerate(chosen_global):
        pos = bisect.bisect_right(starts, g_idx) - 1
        rg_start, _, path, rg_id = rg_index[pos]
        by_rg[(path, rg_id)].append((out_pos, g_idx - rg_start))

    results: list[dict[str, Any] | None] = [None] * len(chosen_global)
    open_files: dict[Path, Any] = {}
    try:
        for (path, rg_id), picks in by_rg.items():
            pf = open_files.get(path)
            if pf is None:
                pf = pq.ParquetFile(path)
                open_files[path] = pf
            table = pf.read_row_group(rg_id)
            local_indices = [local_idx for _, local_idx in picks]
            sub = table.take(local_indices)
            rows_dict = sub.to_pylist()
            for (out_pos, _), row_obj in zip(picks, rows_dict):
                results[out_pos] = row_obj
    finally:
        open_files.clear()

    return columns, [r for r in results if r is not None]


def _sample_csv_files(
    files: list[Path],
    base_dir: Path | None,
    num_rows: int,
    rng: random.Random,
    with_replacement: bool,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Stream all CSV files with Algorithm R reservoir sampling, then shuffle."""
    reservoir: list[dict[str, Any]] = []
    seen_total = 0
    include_source = base_dir is not None and len(files) > 1

    for path in files:
        rel_source = str(path.relative_to(base_dir)) if include_source and base_dir else path.name
        # Capture sibling inject_time.txt if present (RCAEval format)
        inject_time_path = path.parent / "inject_time.txt"
        inject_time_val = (
            inject_time_path.read_text(encoding="utf-8").strip()
            if inject_time_path.exists()
            else None
        )

        with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.reader(fh)
            raw_header = next(reader, None)
            if not raw_header:
                continue
            headers, kept_indices = _dedupe_headers(raw_header)
            for raw_row in reader:
                if not raw_row:
                    continue
                seen_total += 1
                if len(reservoir) < num_rows:
                    row_dict = {
                        h: (raw_row[i] if i < len(raw_row) else "")
                        for h, i in zip(headers, kept_indices)
                    }
                    if include_source:
                        row_dict["_source_file"] = rel_source
                    if inject_time_val is not None:
                        row_dict["_inject_time"] = inject_time_val
                    reservoir.append(row_dict)
                else:
                    j = rng.randrange(seen_total)
                    if j < num_rows:
                        row_dict = {
                            h: (raw_row[i] if i < len(raw_row) else "")
                            for h, i in zip(headers, kept_indices)
                        }
                        if include_source:
                            row_dict["_source_file"] = rel_source
                        if inject_time_val is not None:
                            row_dict["_inject_time"] = inject_time_val
                        reservoir[j] = row_dict

    if seen_total < num_rows:
        if with_replacement and seen_total > 0:
            reservoir = [reservoir[rng.randrange(seen_total)] for _ in range(num_rows)]
        else:
            print(
                f"[INFO] CSV dataset has {seen_total:,} rows (< requested {num_rows:,}); "
                f"returning all {seen_total:,} rows in random order.",
                file=sys.stderr,
            )

    rng.shuffle(reservoir)

    # Preserve deterministic column order across heterogeneous CSV schemas
    all_cols: list[str] = []
    col_set: set[str] = set()
    for row in reservoir:
        for k in row.keys():
            if k not in col_set:
                col_set.add(k)
                all_cols.append(k)
    return all_cols, reservoir


def _load_json_records(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        records = []
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    # Prometheus query_range JSON format: {"result": [{"metric": {...}, "values": [[ts, val], ...]}]}
    if isinstance(data, dict) and "result" in data and isinstance(data["result"], list):
        records = []
        for series in data["result"]:
            metric_labels = series.get("metric", {})
            for pair in series.get("values", []):
                ts = float(pair[0])
                val = pair[1]
                row: dict[str, Any] = {
                    "timestamp_unix": int(ts) if ts.is_integer() else ts,
                    "timestamp_utc": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                    "cpu_rate_5m": float(val),
                }
                for lk, lv in metric_labels.items():
                    row[f"label_{lk}"] = lv
                records.append(row)
        return records

    if isinstance(data, list):
        return [r if isinstance(r, dict) else {"value": r} for r in data]

    raise ValueError(f"Unsupported JSON structure in {path}")


def _col_letters_to_idx(cell_ref: str) -> int:
    match = re.match(r"([A-Z]+)", cell_ref)
    if not match:
        return 0
    idx = 0
    for ch in match.group(1):
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _load_xlsx_records(path: Path) -> list[dict[str, Any]]:
    """Parse .xlsx without external dependencies, with special handling for HADES energy workbook."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", ns)))

        sheet_root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        grid: list[dict[int, str]] = []
        for row_el in sheet_root.findall(".//m:sheetData/m:row", ns):
            row_map: dict[int, str] = {}
            for cell in row_el.findall("m:c", ns):
                col_idx = _col_letters_to_idx(cell.attrib.get("r", "A1"))
                cell_type = cell.attrib.get("t")
                v_el = cell.find("m:v", ns)
                if v_el is None or v_el.text is None:
                    val = ""
                elif cell_type == "s":
                    val = shared_strings[int(v_el.text)].strip()
                else:
                    val = v_el.text.strip()
                if val != "":
                    row_map[col_idx] = val
            if row_map:
                grid.append(row_map)

    if not grid:
        return []

    # Detect HADES Energy Consumption two-section side-by-side table:
    # Row 0: A="ENERGY CONSUMPTION (J)", I="APPLICATION LATENCY (s)"
    # Row 1: policies repeated for energy (cols 0..5) and latency (cols 8..13)
    if (
        len(grid) >= 3
        and "ENERGY CONSUMPTION" in grid[0].get(0, "").upper()
        and "LATENCY" in grid[0].get(8, "").upper()
    ):
        energy_policies = {c: name for c, name in grid[1].items() if c < 7}
        latency_policies = {c: name for c, name in grid[1].items() if c >= 7}
        policy_to_lat_col = {name: c for c, name in latency_policies.items()}

        records: list[dict[str, Any]] = []
        for scen_idx, row_map in enumerate(grid[2:], start=1):
            for e_col, policy in energy_policies.items():
                e_val = row_map.get(e_col)
                l_col = policy_to_lat_col.get(policy)
                l_val = row_map.get(l_col) if l_col is not None else None
                if e_val is None and l_val is None:
                    continue
                energy_j = float(e_val) if e_val is not None else None
                latency_s = float(l_val) if l_val is not None else None
                records.append(
                    {
                        "scenario_index": scen_idx,
                        "scheduling_policy": policy,
                        "energy_consumption_joules": energy_j,
                        "application_latency_s": latency_s,
                        "application_latency_ms": (latency_s * 1000.0) if latency_s is not None else None,
                    }
                )
        return records

    # Generic fallback: first row is header
    max_col = max(max(r.keys()) for r in grid)
    raw_headers = [grid[0].get(i, f"col_{i}") for i in range(max_col + 1)]
    headers, kept_indices = _dedupe_headers(raw_headers)
    records = []
    for row_map in grid[1:]:
        records.append({h: row_map.get(i, "") for h, i in zip(headers, kept_indices)})
    return records


def discover_input(input_path: Path) -> tuple[str, list[Path], Path | None]:
    """Identify dataset format and list of files to read."""
    if input_path.is_file():
        ext = input_path.suffix.lower()
        if ext == ".parquet":
            return "parquet", [input_path], None
        if ext == ".csv":
            return "csv", [input_path], None
        if ext in (".json", ".jsonl"):
            return "json", [input_path], None
        if ext == ".xlsx":
            return "xlsx", [input_path], None
        raise ValueError(f"Unsupported file extension: {ext}")

    if not input_path.is_dir():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")

    for fmt, pattern in [
        ("parquet", "*.parquet"),
        ("csv", "*.csv"),
        ("json", "*.json"),
        ("xlsx", "*.xlsx"),
    ]:
        matches = sorted(
            p for p in input_path.rglob(pattern)
            if p.is_file() and not p.name.startswith(".") and p.name != "record.json"
        )
        if matches:
            return fmt, matches, input_path

    raise ValueError(f"No supported dataset files found under {input_path}")


def write_csv(output_path: Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in columns})


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Randomly sample N rows (not in order) from any dataset (Parquet, CSV, JSON, XLSX)."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Path to dataset file or directory containing dataset files.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Output CSV path for the random sample.",
    )
    parser.add_argument(
        "-n",
        "--num-rows",
        type=int,
        default=10000,
        help="Number of random rows to sample (default: 10000).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility; pass -1 for non-deterministic sampling (default: 42).",
    )
    parser.add_argument(
        "--with-replacement",
        action="store_true",
        help="If the dataset has fewer than --num-rows rows, sample with replacement to reach --num-rows.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.num_rows <= 0:
        raise ValueError("--num-rows must be a positive integer.")

    rng = random.Random() if args.seed < 0 else random.Random(args.seed)
    fmt, files, base_dir = discover_input(args.input)
    print(f"[INFO] Detected format={fmt} ({len(files)} file(s)) from {args.input}")

    if fmt == "parquet":
        columns, rows = _sample_parquet(files, args.num_rows, rng, args.with_replacement)
    elif fmt == "csv":
        columns, rows = _sample_csv_files(files, base_dir, args.num_rows, rng, args.with_replacement)
    elif fmt == "json":
        all_records: list[dict[str, Any]] = []
        for f in files:
            all_records.extend(_load_json_records(f))
        rows = _sample_records_in_memory(all_records, args.num_rows, rng, args.with_replacement)
        columns = list(rows[0].keys()) if rows else []
    elif fmt == "xlsx":
        all_records = []
        for f in files:
            all_records.extend(_load_xlsx_records(f))
        rows = _sample_records_in_memory(all_records, args.num_rows, rng, args.with_replacement)
        columns = list(rows[0].keys()) if rows else []
    else:
        raise ValueError(f"Unhandled format: {fmt}")

    write_csv(args.output, columns, rows)
    print(f"[OK] Wrote {len(rows):,} randomly ordered rows ({len(columns)} columns) -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
