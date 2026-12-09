CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS decisions (
    id UUID PRIMARY KEY,
    time TIMESTAMPTZ NOT NULL,
    snapshot_id UUID NOT NULL,
    verdict TEXT NOT NULL
        CHECK (verdict in ('NO_ACTION')),
    reasoning JSONB
);

CREATE TABLE IF NOT EXISTS telemetry (
    time TIMESTAMPTZ NOT NULL,
    snapshot_id UUID NOT NULL,
    node_id TEXT NOT NULL,
    decision_id UUID REFERENCES decisions (id),
    alignment_regime TEXT,
    combined_fault_active BOOLEAN,
    ran_scenario_id TEXT,
    ran_slice_type TEXT,
    ran_ue_id TEXT,
    ran_throughput_mbps DOUBLE PRECISION,
    ran_rx_mbps DOUBLE PRECISION,
    ran_tx_mbps DOUBLE PRECISION,
    ran_latency_ms DOUBLE PRECISION,
    ran_latency_p95_ms DOUBLE PRECISION,
    ran_packet_loss_ratio DOUBLE PRECISION,
    ran_traffic_loss_ratio DOUBLE PRECISION,
    ran_dl_bler DOUBLE PRECISION,
    ran_ul_bler DOUBLE PRECISION,
    ran_prb_utilization DOUBLE PRECISION,
    ran_ul_nprb DOUBLE PRECISION,
    ran_dl_mcs DOUBLE PRECISION,
    ran_ul_mcs DOUBLE PRECISION,
    ran_fault_active BOOLEAN,
    ran_fault_type TEXT,
    ran_sla_violation BOOLEAN,
    ran_control_epoch INTEGER,
    k8s_pod_cpu_pct DOUBLE PRECISION,
    k8s_cluster_cpu_total DOUBLE PRECISION,
    k8s_pod_memory_bytes DOUBLE PRECISION,
    k8s_cluster_memory_bytes_total DOUBLE PRECISION,
    k8s_request_load DOUBLE PRECISION,
    k8s_cluster_request_load_total DOUBLE PRECISION,
    k8s_service_latency_ms DOUBLE PRECISION,
    k8s_service_latency_p50_ms DOUBLE PRECISION,
    k8s_service_latency_p90_ms DOUBLE PRECISION,
    k8s_error_rate DOUBLE PRECISION,
    k8s_fault_active BOOLEAN,
    k8s_fault_type TEXT,
    k8s_cluster_cpu_cores_5m DOUBLE PRECISION,
    nfv_scheduling_policy TEXT,
    nfv_energy_joules DOUBLE PRECISION,
    nfv_placement_latency_ms DOUBLE PRECISION,
    end_to_end_latency_ms DOUBLE PRECISION,
    throughput_mbps_per_cpu_core DOUBLE PRECISION,
    requests_per_cpu_core DOUBLE PRECISION,
    joules_per_mbit DOUBLE PRECISION,
    joules_per_1000_requests DOUBLE PRECISION,
    PRIMARY KEY (time, snapshot_id, node_id),
    UNIQUE (time, decision_id)
);

SELECT create_hypertable('telemetry', by_range('time'), if_not_exists => TRUE);
