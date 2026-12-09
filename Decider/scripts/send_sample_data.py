#!/usr/bin/env python3
"""Stream rows from data/combined_dataset.csv to the Decider telemetry API.

Each CSV row is converted into a TelemetryDataDTO JSON payload with:
  - time: parsed from ran_timestamp_utc as an ISO-8601 UTC instant
  - snapshot_id: random UUIDv4
  - node_id: random UUIDv4
  - decision_id: null

By default, requests are sent at 1 request every 50 ms (20 req/s) to
http://localhost:21746/decider/telemetry.
"""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import math
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

DEFAULT_URL = "http://localhost:21746/decider/telemetry"
DEFAULT_INTERVAL_MS = 50.0
DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "data" / "combined_dataset.csv"

STRING_FIELDS = (
    "alignment_regime",
    "ran_scenario_id",
    "ran_slice_type",
    "ran_ue_id",
    "ran_fault_type",
    "k8s_fault_type",
    "nfv_scheduling_policy",
)

BOOL_FIELDS = (
    "combined_fault_active",
    "ran_fault_active",
    "ran_sla_violation",
    "k8s_fault_active",
)

INT_FIELDS = ("ran_control_epoch",)

FLOAT_FIELDS = (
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
    "k8s_cluster_cpu_cores_5m",
    "nfv_energy_joules",
    "nfv_placement_latency_ms",
    "end_to_end_latency_ms",
    "throughput_mbps_per_cpu_core",
    "requests_per_cpu_core",
    "joules_per_mbit",
    "joules_per_1000_requests",
)


def parse_timestamp(value: str | None) -> str:
    if not value or not value.strip():
        raise ValueError("Missing ran_timestamp_utc value")
    dt = datetime.fromisoformat(value.strip()).astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def parse_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def parse_optional_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    stripped = value.strip().lower()
    if not stripped:
        return None
    if stripped == "true":
        return True
    if stripped == "false":
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


def parse_optional_int(value: str | None) -> int | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    return int(stripped)


def parse_optional_float(value: str | None) -> float | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    parsed = float(stripped)
    if math.isnan(parsed) or math.isinf(parsed):
        return None
    return parsed


def row_to_payload(row: dict[str, str]) -> dict[str, Any]:
    """Convert a CSV row from combined_dataset.csv into a TelemetryDataDTO payload."""
    payload: dict[str, Any] = {
        "time": parse_timestamp(row.get("ran_timestamp_utc")),
        "snapshot_id": str(uuid.uuid4()),
        "node_id": str(uuid.uuid4()),
        "decision_id": None,
    }

    for field in STRING_FIELDS:
        payload[field] = parse_optional_str(row.get(field))
    for field in BOOL_FIELDS:
        payload[field] = parse_optional_bool(row.get(field))
    for field in INT_FIELDS:
        payload[field] = parse_optional_int(row.get(field))
    for field in FLOAT_FIELDS:
        payload[field] = parse_optional_float(row.get(field))

    return payload


class TelemetryClient:
    """Persistent HTTP/1.1 client for posting telemetry JSON payloads."""

    def __init__(self, url: str, timeout: float) -> None:
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError(f"Invalid HTTP URL: {url!r}")

        self._scheme = parsed.scheme
        self._host = parsed.hostname
        self._port = parsed.port or (443 if parsed.scheme == "https" else 80)
        self._path = parsed.path or "/"
        if parsed.query:
            self._path = f"{self._path}?{parsed.query}"
        self._timeout = timeout
        self._conn: http.client.HTTPConnection | None = None

    def _connect(self) -> http.client.HTTPConnection:
        if self._conn is None:
            if self._scheme == "https":
                self._conn = http.client.HTTPSConnection(
                    self._host, self._port, timeout=self._timeout
                )
            else:
                self._conn = http.client.HTTPConnection(
                    self._host, self._port, timeout=self._timeout
                )
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def post_json(self, body: bytes) -> tuple[int, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Connection": "keep-alive",
        }
        # Retry once if the server closed a previously kept-alive connection.
        for attempt in range(2):
            conn = self._connect()
            try:
                conn.request("POST", self._path, body=body, headers=headers)
                response = conn.getresponse()
                resp_body = response.read().decode("utf-8", errors="replace")
                return response.status, resp_body
            except (
                http.client.RemoteDisconnected,
                http.client.CannotSendRequest,
                http.client.BadStatusLine,
                BrokenPipeError,
                ConnectionResetError,
            ):
                self.close()
                if attempt == 1:
                    raise
        raise RuntimeError("Unreachable")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send sample telemetry rows from data/combined_dataset.csv to the Decider API."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=DEFAULT_DATASET,
        help=f"Path to the input CSV dataset (default: {DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help=f"Decider telemetry endpoint URL (default: {DEFAULT_URL})",
    )

    rate_group = parser.add_mutually_exclusive_group()
    rate_group.add_argument(
        "--interval-ms",
        type=float,
        default=None,
        help=f"Delay between requests in milliseconds (default: {DEFAULT_INTERVAL_MS:g} ms)",
    )
    rate_group.add_argument(
        "--rate",
        type=float,
        default=None,
        help="Send rate in requests per second (overrides --interval-ms, e.g. 20 for 50 ms)",
    )

    parser.add_argument(
        "-n",
        "--limit",
        type=int,
        default=None,
        help="Maximum number of rows to send (default: all rows)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP request timeout in seconds (default: 10.0)",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Abort immediately if a request fails or returns a non-2xx status",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse rows and print JSON payloads without sending HTTP requests",
    )
    parser.add_argument(
        "--log-every",
        type=int,
        default=100,
        help="Print a progress update every N requests (0 to disable, default: 100)",
    )

    args = parser.parse_args(argv)

    if args.rate is not None:
        if args.rate <= 0:
            parser.error("--rate must be greater than 0")
        args.interval_s = 1.0 / args.rate
    else:
        interval_ms = DEFAULT_INTERVAL_MS if args.interval_ms is None else args.interval_ms
        if interval_ms < 0:
            parser.error("--interval-ms must be >= 0")
        args.interval_s = interval_ms / 1000.0

    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be >= 0")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than 0")
    if args.log_every < 0:
        parser.error("--log-every must be >= 0")

    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.input.is_file():
        print(f"Error: dataset file not found: {args.input}", file=sys.stderr)
        return 1

    client = None if args.dry_run else TelemetryClient(args.url, timeout=args.timeout)

    sent = 0
    succeeded = 0
    failed = 0
    started_at = time.monotonic()
    next_send = started_at

    mode = "DRY RUN" if args.dry_run else f"POST {args.url}"
    print(
        f"Streaming {args.input} -> {mode} "
        f"(interval={args.interval_s * 1000:.2f} ms"
        + (f", limit={args.limit}" if args.limit is not None else "")
        + ")"
    )

    try:
        with args.input.open("r", encoding="utf-8", newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            for row_num, row in enumerate(reader, start=1):
                if args.limit is not None and sent >= args.limit:
                    break

                if sent > 0 and args.interval_s > 0:
                    next_send += args.interval_s
                    delay = next_send - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                    else:
                        next_send = time.monotonic()

                payload = row_to_payload(row)
                body = json.dumps(payload, allow_nan=False).encode("utf-8")
                sent += 1

                if args.dry_run:
                    print(body.decode("utf-8"))
                    succeeded += 1
                    continue

                assert client is not None
                try:
                    status, resp_body = client.post_json(body)
                except Exception as exc:
                    failed += 1
                    print(
                        f"[row {row_num}] Request error: {exc}",
                        file=sys.stderr,
                    )
                    if args.stop_on_error:
                        break
                    continue

                if 200 <= status < 300:
                    succeeded += 1
                else:
                    failed += 1
                    print(
                        f"[row {row_num}] HTTP {status}: {resp_body}",
                        file=sys.stderr,
                    )
                    if args.stop_on_error:
                        break

                if args.log_every > 0 and sent % args.log_every == 0:
                    elapsed = time.monotonic() - started_at
                    actual_rate = sent / elapsed if elapsed > 0 else 0.0
                    print(
                        f"Sent {sent} requests ({succeeded} ok, {failed} failed) "
                        f"in {elapsed:.1f}s ({actual_rate:.1f} req/s)"
                    )
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
    finally:
        if client is not None:
            client.close()

    elapsed = time.monotonic() - started_at
    actual_rate = sent / elapsed if elapsed > 0 else 0.0
    print(
        f"Done: sent={sent}, succeeded={succeeded}, failed={failed}, "
        f"elapsed={elapsed:.2f}s ({actual_rate:.1f} req/s)"
    )
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
