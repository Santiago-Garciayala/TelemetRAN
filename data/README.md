# TelemetRAN Combined Telemetry Dataset

[`combined_dataset.csv`](./combined_dataset.csv) is a **10,000-row × 47-column** composite telemetry dataset combining O-RAN radio/slice KPIs, Kubernetes pod/service metrics, cluster CPU usage, and NFV/Kubernetes scheduling energy measurements for prototyping the TelemetRAN Telemetry API and optimization decider.

![Combined Telemetry Dataset Regime Summary](../figures/combined_dataset_summary.png)

---

## Original Source Datasets

| Domain | Dataset | Rows Used (Raw Total) | Source Link |
|---|---|---:|---|
| **O-RAN RAN & Slice KPIs** *(anchor)* | DeepORAN 6G O-RAN Network Slice Dataset (OAI RFsim + FlexRIC) | 10,000 (13,000,000) | [Kaggle (`ranatariq09/deeporan-agent-6g-o-ran-network-slice-dataset`)](https://www.kaggle.com/datasets/ranatariq09/deeporan-agent-6g-o-ran-network-slice-dataset) |
| **Kubernetes Pod & Service Telemetry** | RCAEval (`RE1-OB` Online Boutique metrics suite) | 10,000 (262,751) | [Zenodo (`10.5281/zenodo.14590730`)](https://zenodo.org/records/14590730) · [GitHub](https://github.com/phamquiluan/RCAEval) |
| **Production K8s Cluster CPU Rate** | Anonymized Kubernetes Prometheus CPU Dataset (5m rolling rate) | 4,435 (4,435) | [GitHub (`saibot94/cpu-dataset-prometheus`)](https://github.com/saibot94/cpu-dataset-prometheus) |
| **NFV / K8s Energy & Placement** | HADES Energy-Efficient Placement & Resource Allocation Dataset | 180 (30 scenarios × 6 policies) | [Zenodo (`10.5281/zenodo.7712024`)](https://zenodo.org/records/7712024) |

---

## Generation Steps

1. **Random Non-Ordered Sampling ([`processing_scripts/sample_dataset.py`](./processing_scripts/sample_dataset.py))**
   - Sampled **10,000 rows uniformly at random (shuffled, not in chronological order)** from DeepORAN (via direct Parquet row-group indexing) and RCAEval `RE1-OB` (via streaming reservoir sampling across all 125 fault runs, preserving `_source_file` and `_inject_time`).
   - Parsed Prometheus JSON (`data-jan-2022.json`, 4,435 rows) and unpivoted HADES energy/latency spreadsheets (`180` tidy scenario × policy rows) in random shuffled order.
   - Sample size is configurable via `-n` / `--num-rows` (default `10000`, reproducible via `--seed 42`).

2. **Regime-Aligned Horizontal Merge ([`processing_scripts/combine_datasets.py`](./processing_scripts/combine_datasets.py))**
   - **Shared operating regimes:** Classified the 10,000 DeepORAN anchor rows into 5 regimes:
     - `low_load` (`off_peak`, 911 rows)
     - `normal` (`normal`, `mixed`, `mmtc_burst`, 3,426 rows)
     - `high_load` (`peak`, `embb_heavy`, `urllc_heavy`, `prb_contention`, 4,143 rows)
     - `fault_delay` (`backhaul_delay`, 783 rows)
     - `fault_loss` (`backhaul_loss`, 737 rows)
   - **Cross-dataset bucketing:**
     - **RCAEval:** Active `delay` and `loss` faults pair directly with `fault_delay` and `fault_loss`. Healthy runs with request-load metrics (`cpu`/`mem` pre-fault windows) are ranked by combined cluster CPU + service latency into `low_load`, `normal`, and healthy `high_load`; active `cpu`/`mem` stress faults join `high_load`.
     - **Prometheus CPU:** Split by `cpu_rate_5m` quartiles (`<= Q25` → `low_load`, `Q25–Q75` → `normal`, `> Q75` → `high_load`; `<= Q50` → `fault_delay`/`fault_loss` to stay consistent with throttled K8s CPU during backhaul faults).
     - **HADES Energy:** Bucketed by energy quartiles (`<= Q25` → `low_load`, `Q25–Q75` → `normal`/`fault_delay`/`fault_loss`, `> Q75` → `high_load`) and resampled with replacement via **smoothed bootstrapping** (`--hades-jitter 0.03`, reflected strictly within each policy's real `[min, max]` bounds so zero extrapolation or edge pile-up occurs).
   - **Within-regime pairing:** Paired rows across the 4 sources inside each regime using noisy percentile-rank matching (`--rank-jitter 0.10`), preserving DeepORAN's shuffled row order.

3. **Schema Normalization & Derived Metrics**
   - Namespaced columns by source (`ran_*`, `k8s_*`, `nfv_*`), converted all latencies to milliseconds, and computed proposal-aligned derived metrics on every merged row:
     - `end_to_end_latency_ms`
     - `throughput_mbps_per_cpu_core`
     - `requests_per_cpu_core`
     - `joules_per_mbit`
     - `joules_per_1000_requests`
   - Exported the regime summary figure (`--summary`) to [`../figures/combined_dataset_summary.png`](../figures/combined_dataset_summary.png).

---

## Methodological Note
Each source dataset's marginal distributions and intra-domain relationships are genuine measurements from its respective testbed, while the cross-domain pairing is a **regime-aligned composite join** intended for prototyping the Telemetry API and optimization decider. If training ML models, split the raw smaller datasets (HADES and Prometheus CPU) into train/validation/test sets *before* resampling to prevent leakage across splits.
