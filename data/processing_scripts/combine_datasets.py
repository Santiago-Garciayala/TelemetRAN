#!/usr/bin/env python3
"""Combine sampled DeepORAN, RCAEval, Prometheus CPU, and HADES datasets into one
regime-aligned, 10,000-row composite dataset for the FYP telemetry & optimization pipeline.

Methodology (composite horizontal merge):
  1. DeepORAN (anchor, default 10,000 rows) is classified into 5 operational regimes:
       - low_load    : off_peak
       - normal      : normal, mixed, mmtc_burst
       - high_load   : peak, embb_heavy, urllc_heavy, prb_contention
       - fault_delay : backhaul_delay (fault_active=True)
       - fault_loss  : backhaul_loss  (fault_active=True)
  2. RCAEval (RE1-OB), Prometheus CPU, and HADES Energy are bucketed into matching regimes:
       - RCAEval delay/loss active faults pair directly with DeepORAN fault_delay / fault_loss.
       - RCAEval healthy rows are bucketed by cluster CPU quartiles; active cpu/mem stress
         rows join the high_load bucket to capture Kubernetes resource saturation.
       - Prometheus CPU rows are bucketed by cpu_rate_5m quartiles (Q1 -> low_load,
         Q2-Q3 -> normal, Q4 -> high_load / faults).
       - HADES Energy rows are bucketed by energy quartiles (across all policies or filtered
         via --hades-policy), resampled with replacement (smoothed bootstrap), and optionally
         perturbed by small relative Gaussian jitter clamped strictly to each policy's
         observed [min, max] bounds so no extrapolation occurs.
  3. Within each regime, rows are paired via noisy percentile-rank matching (--rank-jitter)
     so higher RAN utilization correlates realistically with higher K8s CPU and energy draw.
  4. Proposal-aligned derived metrics (end-to-end latency, Mbps/core, requests/core,
     J/Mbit, J/1000 requests) are computed on every merged row.
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

OUTPUT_COLUMNS = [
    # Unified context & provenance
    "row_id",
    "alignment_regime",
    "combined_fault_active",
    "ran_timestamp_utc",
    "ran_scenario_id",
    "ran_slice_type",
    "ran_ue_id",
    # RAN service & radio performance (DeepORAN)
    "ran_throughput_mbps",
    "ran_rx_mbps",
    "ran_tx_mbps",
    "ran_latency_ms",
    "ran_latency_p95_ms",
    "ran_packet_loss_ratio",
    "ran_traffic_loss_ratio",
    "ran_dl_bler",
    "ran_ul_bler",
    "ran_prb_utilization",
    "ran_ul_nprb",
    "ran_dl_mcs",
    "ran_ul_mcs",
    "ran_fault_active",
    "ran_fault_type",
    "ran_sla_violation",
    "ran_control_epoch",
    # Kubernetes pod & service telemetry (RCAEval RE1-OB)
    "k8s_service",
    "k8s_scenario_id",
    "k8s_pod_cpu_pct",
    "k8s_cluster_cpu_total",
    "k8s_pod_memory_bytes",
    "k8s_cluster_memory_bytes_total",
    "k8s_request_load",
    "k8s_cluster_request_load_total",
    "k8s_service_latency_ms",
    "k8s_service_latency_p50_ms",
    "k8s_service_latency_p90_ms",
    "k8s_error_rate",
    "k8s_fault_active",
    "k8s_fault_type",
    # Kubernetes cluster CPU rate (Prometheus production K8s)
    "k8s_cluster_cpu_cores_5m",
    # Energy efficiency & scheduling policy (HADES smoothed bootstrap)
    "nfv_scheduling_policy",
    "nfv_energy_joules",
    "nfv_placement_latency_ms",
    # Derived FYP efficiency & performance metrics
    "end_to_end_latency_ms",
    "throughput_mbps_per_cpu_core",
    "requests_per_cpu_core",
    "joules_per_mbit",
    "joules_per_1000_requests",
]

REGIME_ORDER = ["low_load", "normal", "high_load", "fault_delay", "fault_loss"]


def _to_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if s == "" or s.lower() in ("nan", "none", "null"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _reflect(val: float, low: float, high: float) -> float:
    """Reflect out-of-bounds jitter back inside [low, high] to avoid boundary pile-ups."""
    if high <= low:
        return low
    span = high - low
    if val < low:
        val = low + ((low - val) % (2.0 * span))
        if val > high:
            val = high - (val - high)
    elif val > high:
        val = high - ((val - high) % (2.0 * span))
        if val < low:
            val = low + (low - val)
    return max(low, min(high, val))


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(q * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def _percentile_ranks(values: list[float]) -> list[float]:
    n = len(values)
    if n <= 1:
        return [0.5] * n
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    for pos, idx in enumerate(order):
        ranks[idx] = pos / (n - 1)
    return ranks


def _noisy_rank_order(scores: list[float], rng: random.Random, rank_jitter: float) -> list[int]:
    """Return indices ordered by percentile rank + Gaussian jitter."""
    ranks = _percentile_ranks(scores)
    noisy = [r + (rng.gauss(0.0, rank_jitter) if rank_jitter > 0 else 0.0) for r in ranks]
    return sorted(range(len(scores)), key=lambda i: noisy[i])


def _sample_bucket(pool: list[dict[str, Any]], target_n: int, rng: random.Random) -> list[dict[str, Any]]:
    """Sample target_n items from pool (without replacement if possible, else with replacement)."""
    if not pool:
        raise ValueError("Cannot sample from an empty regime bucket.")
    if target_n <= len(pool):
        return rng.sample(pool, target_n)
    # Include all items at least once when target_n > len(pool), then top up with replacement
    full_copies, remainder = divmod(target_n, len(pool))
    picked: list[dict[str, Any]] = []
    for _ in range(full_copies):
        picked.extend(pool)
    if remainder:
        picked.extend(rng.sample(pool, remainder))
    rng.shuffle(picked)
    return picked


def _classify_deeporan_regime(row: dict[str, Any]) -> str:
    scen = str(row.get("scenario_id", "")).strip()
    if scen == "backhaul_delay":
        return "fault_delay"
    if scen == "backhaul_loss":
        return "fault_loss"
    if scen == "off_peak":
        return "low_load"
    if scen in ("peak", "embb_heavy", "urllc_heavy", "prb_contention"):
        return "high_load"
    return "normal"


def _load_deeporan(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for src in csv.DictReader(fh):
            prb = _to_float(src.get("prb_utilization")) or 0.0
            thr = _to_float(src.get("throughput_mbps")) or 0.0
            lat = _to_float(src.get("rtt_avg_ms"))
            if lat is None:
                lat = _to_float(src.get("latency_ms"))
            rows.append(
                {
                    "regime": _classify_deeporan_regime(src),
                    "ran_timestamp_utc": src.get("timestamp_utc", ""),
                    "ran_scenario_id": src.get("scenario_id", ""),
                    "ran_slice_type": src.get("slice_type", ""),
                    "ran_ue_id": src.get("ue_id", "") or src.get("gnb_id", ""),
                    "ran_throughput_mbps": thr,
                    "ran_rx_mbps": _to_float(src.get("rx_mbps")),
                    "ran_tx_mbps": _to_float(src.get("tx_mbps")),
                    "ran_latency_ms": lat,
                    "ran_latency_p95_ms": _to_float(src.get("rtt_p95_ms")),
                    "ran_packet_loss_ratio": _to_float(src.get("packet_loss_ratio")),
                    "ran_traffic_loss_ratio": _to_float(src.get("traffic_loss_ratio")),
                    "ran_dl_bler": _to_float(src.get("dl_bler")),
                    "ran_ul_bler": _to_float(src.get("ul_bler")),
                    "ran_prb_utilization": prb,
                    "ran_ul_nprb": _to_float(src.get("ul_nprb")),
                    "ran_dl_mcs": _to_float(src.get("dl_mcs")),
                    "ran_ul_mcs": _to_float(src.get("ul_mcs")),
                    "ran_fault_active": str(src.get("fault_active", "")).lower() == "true",
                    "ran_fault_type": src.get("fault_type", ""),
                    "ran_sla_violation": str(src.get("sla_violation", "")).lower(),
                    "ran_control_epoch": src.get("control_epoch", ""),
                    # Load proxy components (normalized after loading)
                    "_prb": prb,
                    "_thr": thr,
                }
            )
    # Build combined normalized load score (PRB + throughput rank)
    prb_ranks = _percentile_ranks([r["_prb"] for r in rows])
    thr_ranks = _percentile_ranks([r["_thr"] for r in rows])
    for r, pr, tr in zip(rows, prb_ranks, thr_ranks):
        r["_load_score"] = 0.65 * pr + 0.35 * tr
    return rows


def _load_rcaeval_buckets(path: Path) -> dict[str, list[dict[str, Any]]]:
    parsed: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for src in csv.DictReader(fh):
            source_file = src.get("_source_file", "")
            parts = Path(source_file).parts
            scenario = parts[0] if parts else "rcaeval_unknown"
            target_svc, fault_kind = (
                scenario.rsplit("_", 1) if "_" in scenario else (scenario, "")
            )

            ts_num = _to_float(src.get("time"))
            inject_ts = _to_float(src.get("_inject_time"))
            is_fault = (ts_num is not None and inject_ts is not None and ts_num >= inject_ts)

            svc_cpu = _to_float(src.get(f"{target_svc}_cpu"))
            svc_mem = _to_float(src.get(f"{target_svc}_mem"))
            svc_load = _to_float(src.get(f"{target_svc}_load"))
            svc_lat = _to_float(src.get(f"{target_svc}_latency"))
            svc_lat50 = _to_float(src.get(f"{target_svc}_latency-50"))
            svc_lat90 = _to_float(src.get(f"{target_svc}_latency-90"))

            cpu_vals = [v for k, raw in src.items() if k.endswith("_cpu") and (v := _to_float(raw)) is not None]
            mem_vals = [v for k, raw in src.items() if k.endswith("_mem") and (v := _to_float(raw)) is not None]
            load_vals = [v for k, raw in src.items() if k.endswith("_load") and (v := _to_float(raw)) is not None]
            err_vals = [v for k, raw in src.items() if k.endswith("_error") and (v := _to_float(raw)) is not None]

            cluster_cpu = round(sum(cpu_vals), 6) if cpu_vals else None
            cluster_mem = sum(mem_vals) if mem_vals else None
            cluster_load = round(sum(load_vals), 6) if load_vals else None
            err_total = round(sum(err_vals), 6) if err_vals else 0.0

            lat_ms = None
            if svc_lat is not None:
                lat_ms = round(svc_lat * 1000.0, 6)
            elif svc_lat50 is not None:
                lat_ms = round(svc_lat50 * 1000.0, 6)

            parsed.append(
                {
                    "k8s_service": target_svc,
                    "k8s_scenario_id": scenario,
                    "k8s_pod_cpu_pct": svc_cpu,
                    "k8s_cluster_cpu_total": cluster_cpu,
                    "k8s_pod_memory_bytes": svc_mem,
                    "k8s_cluster_memory_bytes_total": cluster_mem,
                    "k8s_request_load": svc_load,
                    "k8s_cluster_request_load_total": cluster_load,
                    "k8s_service_latency_ms": lat_ms,
                    "k8s_service_latency_p50_ms": round(svc_lat50 * 1000.0, 6) if svc_lat50 is not None else None,
                    "k8s_service_latency_p90_ms": round(svc_lat90 * 1000.0, 6) if svc_lat90 is not None else None,
                    "k8s_error_rate": err_total,
                    "k8s_fault_active": is_fault,
                    "k8s_fault_type": fault_kind if is_fault else "",
                    "_fault_kind": fault_kind,
                    "_load_score": cluster_cpu if cluster_cpu is not None else 0.0,
                }
            )

    # Use healthy runs that carry request-load telemetry (cpu/mem pre-fault windows) for
    # low_load / normal / healthy high_load so derived request-efficiency metrics stay populated.
    healthy_with_load = [
        r
        for r in parsed
        if not r["k8s_fault_active"]
        and r["k8s_cluster_cpu_total"] is not None
        and r["k8s_cluster_request_load_total"] is not None
    ]
    # Rank healthy rows by combined cluster CPU + service latency so low_load has both low CPU and low latency
    cpu_ranks = _percentile_ranks([r["k8s_cluster_cpu_total"] for r in healthy_with_load])
    lat_ranks = _percentile_ranks(
        [r["k8s_service_latency_ms"] if r["k8s_service_latency_ms"] is not None else 0.0 for r in healthy_with_load]
    )
    healthy_scores = [0.70 * c + 0.30 * l for c, l in zip(cpu_ranks, lat_ranks)]
    sorted_scores = sorted(healthy_scores)
    q25 = _quantile(sorted_scores, 0.25)
    q75 = _quantile(sorted_scores, 0.75)

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r, sc in zip(healthy_with_load, healthy_scores):
        if sc <= q25:
            buckets["low_load"].append(r)
        elif sc <= q75:
            buckets["normal"].append(r)
        else:
            buckets["high_load"].append(r)

    for r in parsed:
        if not r["k8s_fault_active"]:
            continue
        if r["_fault_kind"] == "delay":
            buckets["fault_delay"].append(r)
        elif r["_fault_kind"] == "loss":
            buckets["fault_loss"].append(r)
        elif r["_fault_kind"] in ("cpu", "mem"):
            buckets["high_load"].append(r)
    return buckets


def _load_prometheus_cpu_buckets(path: Path) -> dict[str, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for src in csv.DictReader(fh):
            val = _to_float(src.get("cpu_rate_5m"))
            if val is None:
                continue
            rows.append({"k8s_cluster_cpu_cores_5m": val, "_load_score": val})

    sorted_vals = sorted(r["k8s_cluster_cpu_cores_5m"] for r in rows)
    q25 = _quantile(sorted_vals, 0.25)
    q50 = _quantile(sorted_vals, 0.50)
    q75 = _quantile(sorted_vals, 0.75)

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        v = r["k8s_cluster_cpu_cores_5m"]
        if v <= q25:
            buckets["low_load"].append(r)
        elif v <= q75:
            buckets["normal"].append(r)
        else:
            buckets["high_load"].append(r)
        # During backhaul delay/loss, incoming traffic throttles so K8s CPU stays low-to-moderate
        if v <= q50:
            buckets["fault_delay"].append(r)
            buckets["fault_loss"].append(r)
    return buckets


def _load_hades_buckets(
    path: Path,
    policy_filter: str,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, tuple[float, float]]]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for src in csv.DictReader(fh):
            pol = src.get("scheduling_policy", "").strip()
            if policy_filter != "all" and pol != policy_filter:
                continue
            energy = _to_float(src.get("energy_consumption_joules"))
            lat_ms = _to_float(src.get("application_latency_ms"))
            if energy is None or lat_ms is None:
                continue
            rows.append(
                {
                    "nfv_scheduling_policy": pol,
                    "nfv_energy_joules": energy,
                    "nfv_placement_latency_ms": lat_ms,
                    "_load_score": energy,
                }
            )

    if not rows:
        raise ValueError(f"No HADES rows matched policy_filter={policy_filter!r}")

    # Compute strict per-policy observed [min, max] bounds so jitter never extrapolates
    bounds: dict[str, dict[str, tuple[float, float]]] = {}
    by_pol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_pol[r["nfv_scheduling_policy"]].append(r)
    for pol, group in by_pol.items():
        es = [g["nfv_energy_joules"] for g in group]
        ls = [g["nfv_placement_latency_ms"] for g in group]
        bounds[pol] = {
            "energy": (min(es), max(es)),
            "latency": (min(ls), max(ls)),
        }

    sorted_e = sorted(r["nfv_energy_joules"] for r in rows)
    q25 = _quantile(sorted_e, 0.25)
    q75 = _quantile(sorted_e, 0.75)

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        e = r["nfv_energy_joules"]
        if e <= q25:
            buckets["low_load"].append(r)
        elif e <= q75:
            buckets["normal"].append(r)
            buckets["fault_delay"].append(r)
            buckets["fault_loss"].append(r)
        else:
            buckets["high_load"].append(r)
    return buckets, bounds


def _apply_hades_jitter(
    row: dict[str, Any],
    bounds: dict[str, dict[str, tuple[float, float]]],
    jitter_std: float,
    rng: random.Random,
) -> tuple[float, float]:
    pol = row["nfv_scheduling_policy"]
    e = row["nfv_energy_joules"]
    lat = row["nfv_placement_latency_ms"]
    if jitter_std <= 0:
        return round(e, 6), round(lat, 6)

    e_lo, e_hi = bounds[pol]["energy"]
    l_lo, l_hi = bounds[pol]["latency"]
    e_jit = _reflect(e * (1.0 + rng.gauss(0.0, jitter_std)), e_lo, e_hi)
    l_jit = _reflect(lat * (1.0 + rng.gauss(0.0, jitter_std)), l_lo, l_hi)
    return round(e_jit, 6), round(l_jit, 6)


def _fmt(val: Any) -> Any:
    if val is None:
        return ""
    if isinstance(val, bool):
        return "true" if val else "false"
    return val


def _compute_regime_summary(final_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_reg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in final_rows:
        by_reg[row["alignment_regime"]].append(row)

    summary_rows: list[dict[str, Any]] = []
    for reg in REGIME_ORDER:
        grp = by_reg.get(reg, [])
        if not grp:
            continue
        k8s_cpus = [float(r["k8s_cluster_cpu_total"]) for r in grp if r.get("k8s_cluster_cpu_total") not in (None, "")]
        prom_cpus = [float(r["k8s_cluster_cpu_cores_5m"]) for r in grp if r.get("k8s_cluster_cpu_cores_5m") not in (None, "")]
        energies = [float(r["nfv_energy_joules"]) for r in grp if r.get("nfv_energy_joules") not in (None, "")]
        k8s_lats = [float(r["k8s_service_latency_ms"]) for r in grp if r.get("k8s_service_latency_ms") not in (None, "")]
        load_fill_pct = (
            sum(1 for r in grp if r.get("k8s_cluster_request_load_total") not in (None, ""))
            / len(grp)
            * 100.0
        )
        fault_counts = Counter(r["k8s_fault_type"] for r in grp if r.get("k8s_fault_type"))
        fault_str = (
            ", ".join(f"{k} ({v:,})" for k, v in sorted(fault_counts.items()))
            if fault_counts
            else "none"
        )
        summary_rows.append(
            {
                "regime": reg,
                "rows": len(grp),
                "mean_k8s_cpu_pct": statistics.mean(k8s_cpus) if k8s_cpus else 0.0,
                "mean_prom_cpu_cores": statistics.mean(prom_cpus) if prom_cpus else 0.0,
                "mean_energy_j": statistics.mean(energies) if energies else 0.0,
                "mean_k8s_latency_ms": statistics.mean(k8s_lats) if k8s_lats else 0.0,
                "load_fill_pct": load_fill_pct,
                "matched_faults": fault_str,
            }
        )
    return summary_rows


def _export_summary_png(
    final_rows: list[dict[str, Any]],
    output_csv_path: Path,
    args: argparse.Namespace,
) -> Path:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.gridspec import GridSpec
    except ImportError as exc:
        raise RuntimeError(
            "matplotlib is required for --summary. "
            "Run with datasets/processing_scripts/.venv/bin/python."
        ) from exc

    summary = _compute_regime_summary(final_rows)
    out_png = output_csv_path.with_name(f"{output_csv_path.stem}_summary.png")

    regimes = [s["regime"] for s in summary]
    palette = {
        "low_load": "#2A9D8F",
        "normal": "#457B9D",
        "high_load": "#E76F51",
        "fault_delay": "#E9C46A",
        "fault_loss": "#9B5DE5",
    }
    colors = [palette.get(r, "#4C78A8") for r in regimes]

    fig = plt.figure(figsize=(16, 9.5), dpi=200, facecolor="white")
    gs = GridSpec(2, 4, height_ratios=[1.35, 1.0], hspace=0.45, wspace=0.28, figure=fig)

    chart_specs = [
        ("mean_k8s_cpu_pct", "Mean K8s Cluster CPU (%)", "%", ".1f"),
        ("mean_prom_cpu_cores", "Mean Prom CPU (cores)", "cores", ".3f"),
        ("mean_energy_j", "Mean NFV Energy (J)", "Joules", ".2f"),
        ("mean_k8s_latency_ms", "Mean K8s Latency (ms)", "ms", ".1f"),
    ]

    x_pos = list(range(len(regimes)))
    for col_idx, (key, title, ylabel, fmt) in enumerate(chart_specs):
        ax = fig.add_subplot(gs[0, col_idx])
        vals = [s[key] for s in summary]
        bars = ax.bar(x_pos, vals, color=colors, width=0.62, edgecolor="#2B2D42", linewidth=0.6)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#1D3557")
        ax.set_ylabel(ylabel, fontsize=9, color="#333333")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(regimes, rotation=28, ha="right", fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        top = max(vals) if vals else 1.0
        ax.set_ylim(0, top * 1.18 if top > 0 else 1.0)
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + top * 0.025,
                format(val, fmt),
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color="#222222",
            )

    # Bottom full-width regime summary table
    ax_tbl = fig.add_subplot(gs[1, :])
    ax_tbl.axis("off")
    col_labels = [
        "Regime",
        "Rows",
        "Mean K8s CPU (%)",
        "Mean Prom CPU (cores)",
        "Mean Energy (J)",
        "Mean K8s Latency (ms)",
        "Request Load Fill",
        "Matched K8s Faults",
    ]
    cell_text = [
        [
            s["regime"],
            f"{s['rows']:,}",
            f"{s['mean_k8s_cpu_pct']:.1f}",
            f"{s['mean_prom_cpu_cores']:.3f}",
            f"{s['mean_energy_j']:.2f}",
            f"{s['mean_k8s_latency_ms']:.1f}",
            f"{s['load_fill_pct']:.1f}%",
            s["matched_faults"],
        ]
        for s in summary
    ]

    col_widths = [0.10, 0.07, 0.12, 0.14, 0.11, 0.14, 0.12, 0.20]
    table = ax_tbl.table(
        cellText=cell_text,
        colLabels=col_labels,
        colWidths=col_widths,
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9.5)
    table.scale(1.0, 1.85)

    for (r_idx, c_idx), cell in table.get_celld().items():
        cell.set_edgecolor("#D0D7DE")
        cell.set_linewidth(0.7)
        if r_idx == 0:
            cell.set_facecolor("#1D3557")
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#F6F8FA" if r_idx % 2 == 1 else "white")
            if c_idx == 0:
                cell.set_text_props(fontweight="bold", color="#1D3557")

    fig.suptitle(
        f"Combined Telemetry Dataset — Regime Summary ({len(final_rows):,} rows)",
        fontsize=15,
        fontweight="bold",
        color="#1D3557",
        y=0.96,
    )
    fig.text(
        0.5,
        0.915,
        f"Source: {output_csv_path.name}  |  hades_jitter={args.hades_jitter} (reflected), "
        f"hades_policy={args.hades_policy}, rank_jitter={args.rank_jitter}, seed={args.seed}",
        ha="center",
        fontsize=9.5,
        color="#555555",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, bbox_inches="tight", dpi=200, facecolor="white")
    plt.close(fig)
    return out_png


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    default_samples = Path(__file__).resolve().parent / "samples"
    default_output = Path(__file__).resolve().parent / "combined_dataset.csv"

    parser = argparse.ArgumentParser(
        description="Combine sampled DeepORAN, RCAEval, Prometheus CPU, and HADES datasets into a regime-aligned horizontal CSV."
    )
    parser.add_argument("--deeporan", type=Path, default=default_samples / "deeporan_sample.csv")
    parser.add_argument("--rcaeval", type=Path, default=default_samples / "rcaeval_sample.csv")
    parser.add_argument("--prometheus-cpu", type=Path, default=default_samples / "prometheus_cpu_sample.csv")
    parser.add_argument("--hades", type=Path, default=default_samples / "hades_energy_sample.csv")
    parser.add_argument("-o", "--output", type=Path, default=default_output)
    parser.add_argument(
        "--hades-jitter",
        type=float,
        default=0.03,
        help="Relative Gaussian jitter std for HADES smoothed bootstrap, clamped to per-policy [min, max] (default: 0.03; 0 disables jitter).",
    )
    parser.add_argument(
        "--hades-policy",
        type=str,
        default="all",
        help="Filter HADES rows to a single scheduling policy (e.g., 'kube-scheduler') or 'all' (default: all).",
    )
    parser.add_argument(
        "--rank-jitter",
        type=float,
        default=0.10,
        help="Gaussian rank jitter std when pairing rows by load rank within each regime (default: 0.10).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility (default: 42).")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Export a regime summary chart & table PNG to the same folder as --output.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    rng = random.Random(args.seed)

    for label, p in [
        ("deeporan", args.deeporan),
        ("rcaeval", args.rcaeval),
        ("prometheus_cpu", args.prometheus_cpu),
        ("hades", args.hades),
    ]:
        if not p.exists():
            raise FileNotFoundError(f"Sample CSV for {label} not found: {p}")

    deeporan_rows = _load_deeporan(args.deeporan)
    rca_buckets = _load_rcaeval_buckets(args.rcaeval)
    prom_buckets = _load_prometheus_cpu_buckets(args.prometheus_cpu)
    hades_buckets, hades_bounds = _load_hades_buckets(args.hades, args.hades_policy)

    # Group DeepORAN anchor indices by regime (keeping original randomized indices)
    anchor_by_regime: dict[str, list[int]] = defaultdict(list)
    for idx, row in enumerate(deeporan_rows):
        anchor_by_regime[row["regime"]].append(idx)

    merged_rows: list[dict[str, Any] | None] = [None] * len(deeporan_rows)
    regime_counts: Counter[str] = Counter()

    for regime in REGIME_ORDER:
        anchor_indices = anchor_by_regime.get(regime, [])
        n_reg = len(anchor_indices)
        if n_reg == 0:
            continue
        regime_counts[regime] = n_reg

        # Sample matching rows from the 3 auxiliary datasets for this regime
        rca_sample = _sample_bucket(rca_buckets[regime], n_reg, rng)
        prom_sample = _sample_bucket(prom_buckets[regime], n_reg, rng)
        hades_sample = _sample_bucket(hades_buckets[regime], n_reg, rng)

        # Pair within the regime using noisy quantile-rank alignment
        ran_order = _noisy_rank_order(
            [deeporan_rows[i]["_load_score"] for i in anchor_indices], rng, args.rank_jitter
        )
        rca_order = _noisy_rank_order(
            [r["_load_score"] for r in rca_sample], rng, args.rank_jitter
        )
        prom_order = _noisy_rank_order(
            [r["_load_score"] for r in prom_sample], rng, args.rank_jitter
        )
        hades_order = _noisy_rank_order(
            [r["_load_score"] for r in hades_sample], rng, args.rank_jitter
        )

        for pos in range(n_reg):
            orig_idx = anchor_indices[ran_order[pos]]
            ran = deeporan_rows[orig_idx]
            rca = rca_sample[rca_order[pos]]
            prom = prom_sample[prom_order[pos]]
            hades = hades_sample[hades_order[pos]]

            energy_j, place_lat_ms = _apply_hades_jitter(
                hades, hades_bounds, args.hades_jitter, rng
            )

            cpu_cores = prom["k8s_cluster_cpu_cores_5m"]
            ran_thr = ran["ran_throughput_mbps"]
            ran_lat = ran["ran_latency_ms"]
            k8s_lat = rca["k8s_service_latency_ms"]
            k8s_cluster_load = rca["k8s_cluster_request_load_total"]

            e2e_lat = (
                round(ran_lat + k8s_lat + place_lat_ms, 6)
                if (ran_lat is not None and k8s_lat is not None)
                else None
            )
            mbps_per_core = round(ran_thr / cpu_cores, 6) if cpu_cores > 0 else None
            req_per_core = (
                round(k8s_cluster_load / cpu_cores, 6)
                if (k8s_cluster_load is not None and cpu_cores > 0)
                else None
            )
            j_per_mbit = round(energy_j / max(ran_thr, 0.01), 6)
            j_per_1k_req = (
                round((energy_j / max(k8s_cluster_load, 1.0)) * 1000.0, 6)
                if k8s_cluster_load is not None
                else None
            )

            combined_fault = ran["ran_fault_active"] or rca["k8s_fault_active"]

            merged_rows[orig_idx] = {
                "row_id": orig_idx + 1,
                "alignment_regime": regime,
                "combined_fault_active": combined_fault,
                "ran_timestamp_utc": ran["ran_timestamp_utc"],
                "ran_scenario_id": ran["ran_scenario_id"],
                "ran_slice_type": ran["ran_slice_type"],
                "ran_ue_id": ran["ran_ue_id"],
                "ran_throughput_mbps": ran_thr,
                "ran_rx_mbps": ran["ran_rx_mbps"],
                "ran_tx_mbps": ran["ran_tx_mbps"],
                "ran_latency_ms": ran_lat,
                "ran_latency_p95_ms": ran["ran_latency_p95_ms"],
                "ran_packet_loss_ratio": ran["ran_packet_loss_ratio"],
                "ran_traffic_loss_ratio": ran["ran_traffic_loss_ratio"],
                "ran_dl_bler": ran["ran_dl_bler"],
                "ran_ul_bler": ran["ran_ul_bler"],
                "ran_prb_utilization": ran["ran_prb_utilization"],
                "ran_ul_nprb": ran["ran_ul_nprb"],
                "ran_dl_mcs": ran["ran_dl_mcs"],
                "ran_ul_mcs": ran["ran_ul_mcs"],
                "ran_fault_active": ran["ran_fault_active"],
                "ran_fault_type": ran["ran_fault_type"],
                "ran_sla_violation": ran["ran_sla_violation"],
                "ran_control_epoch": ran["ran_control_epoch"],
                "k8s_service": rca["k8s_service"],
                "k8s_scenario_id": rca["k8s_scenario_id"],
                "k8s_pod_cpu_pct": rca["k8s_pod_cpu_pct"],
                "k8s_cluster_cpu_total": rca["k8s_cluster_cpu_total"],
                "k8s_pod_memory_bytes": rca["k8s_pod_memory_bytes"],
                "k8s_cluster_memory_bytes_total": rca["k8s_cluster_memory_bytes_total"],
                "k8s_request_load": rca["k8s_request_load"],
                "k8s_cluster_request_load_total": k8s_cluster_load,
                "k8s_service_latency_ms": k8s_lat,
                "k8s_service_latency_p50_ms": rca["k8s_service_latency_p50_ms"],
                "k8s_service_latency_p90_ms": rca["k8s_service_latency_p90_ms"],
                "k8s_error_rate": rca["k8s_error_rate"],
                "k8s_fault_active": rca["k8s_fault_active"],
                "k8s_fault_type": rca["k8s_fault_type"],
                "k8s_cluster_cpu_cores_5m": round(cpu_cores, 6),
                "nfv_scheduling_policy": hades["nfv_scheduling_policy"],
                "nfv_energy_joules": energy_j,
                "nfv_placement_latency_ms": place_lat_ms,
                "end_to_end_latency_ms": e2e_lat,
                "throughput_mbps_per_cpu_core": mbps_per_core,
                "requests_per_cpu_core": req_per_core,
                "joules_per_mbit": j_per_mbit,
                "joules_per_1000_requests": j_per_1k_req,
            }

    final_rows = [r for r in merged_rows if r is not None]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in final_rows:
            writer.writerow({col: _fmt(row.get(col)) for col in OUTPUT_COLUMNS})

    print(
        f"[OK] Wrote {len(final_rows):,} regime-aligned rows ({len(OUTPUT_COLUMNS)} columns) -> {args.output}"
    )
    print(f"     HADES jitter={args.hades_jitter}, policy={args.hades_policy}, rank_jitter={args.rank_jitter}, seed={args.seed}")
    for reg in REGIME_ORDER:
        print(f"  - {reg:12s}: {regime_counts[reg]:,} rows")

    if args.summary:
        summary_png = _export_summary_png(final_rows, args.output, args)
        print(f"[OK] Exported regime summary graph -> {summary_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
