package telemetran.decider.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.IdClass;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToOne;
import jakarta.persistence.PostLoad;
import jakarta.persistence.PostPersist;
import jakarta.persistence.Table;
import jakarta.persistence.Transient;
import lombok.*;
import org.hibernate.proxy.HibernateProxy;
import org.hibernate.proxy.LazyInitializer;
import org.jspecify.annotations.Nullable;
import org.springframework.data.domain.Persistable;
import telemetran.decider.model.dto.TelemetryDataDTO;

import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "telemetry")
@IdClass(TelemetryDataId.class)
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
@With
@ToString
public class TelemetryData implements Persistable<TelemetryDataId> {

    @Id
    @Column(name = "time", nullable = false)
    private Instant time;

    @Id
    @Column(name = "snapshot_id", nullable = false)
    private UUID snapshotId;

    @Id
    @Column(name = "node_id", nullable = false)
    private String nodeId;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "decision_id")
    @ToString.Exclude
    private Decision decision;

    @Column(name = "alignment_regime")
    private String alignmentRegime;

    @Column(name = "combined_fault_active")
    private Boolean combinedFaultActive;

    // RAN metrics
    @Column(name = "ran_scenario_id")
    private String ranScenarioId;

    @Column(name = "ran_slice_type")
    private String ranSliceType;

    @Column(name = "ran_ue_id")
    private String ranUeId;

    @Column(name = "ran_throughput_mbps")
    private Double ranThroughputMbps;

    @Column(name = "ran_rx_mbps")
    private Double ranRxMbps;

    @Column(name = "ran_tx_mbps")
    private Double ranTxMbps;

    @Column(name = "ran_latency_ms")
    private Double ranLatencyMs;

    @Column(name = "ran_latency_p95_ms")
    private Double ranLatencyP95Ms;

    @Column(name = "ran_packet_loss_ratio")
    private Double ranPacketLossRatio;

    @Column(name = "ran_traffic_loss_ratio")
    private Double ranTrafficLossRatio;

    @Column(name = "ran_dl_bler")
    private Double ranDlBler;

    @Column(name = "ran_ul_bler")
    private Double ranUlBler;

    @Column(name = "ran_prb_utilization")
    private Double ranPrbUtilization;

    @Column(name = "ran_ul_nprb")
    private Double ranUlNprb;

    @Column(name = "ran_dl_mcs")
    private Double ranDlMcs;

    @Column(name = "ran_ul_mcs")
    private Double ranUlMcs;

    @Column(name = "ran_fault_active")
    private Boolean ranFaultActive;

    @Column(name = "ran_fault_type")
    private String ranFaultType;

    @Column(name = "ran_sla_violation")
    private Boolean ranSlaViolation;

    @Column(name = "ran_control_epoch")
    private Integer ranControlEpoch;

    // Kubernetes metrics
    @Column(name = "k8s_pod_cpu_pct")
    private Double k8sPodCpuPct;

    @Column(name = "k8s_cluster_cpu_total")
    private Double k8sClusterCpuTotal;

    @Column(name = "k8s_pod_memory_bytes")
    private Double k8sPodMemoryBytes;

    @Column(name = "k8s_cluster_memory_bytes_total")
    private Double k8sClusterMemoryBytesTotal;

    @Column(name = "k8s_request_load")
    private Double k8sRequestLoad;

    @Column(name = "k8s_cluster_request_load_total")
    private Double k8sClusterRequestLoadTotal;

    @Column(name = "k8s_service_latency_ms")
    private Double k8sServiceLatencyMs;

    @Column(name = "k8s_service_latency_p50_ms")
    private Double k8sServiceLatencyP50Ms;

    @Column(name = "k8s_service_latency_p90_ms")
    private Double k8sServiceLatencyP90Ms;

    @Column(name = "k8s_error_rate")
    private Double k8sErrorRate;

    @Column(name = "k8s_fault_active")
    private Boolean k8sFaultActive;

    @Column(name = "k8s_fault_type")
    private String k8sFaultType;

    @Column(name = "k8s_cluster_cpu_cores_5m")
    private Double k8sClusterCpuCores5m;

    // NFV metrics
    @Column(name = "nfv_scheduling_policy")
    private String nfvSchedulingPolicy;

    @Column(name = "nfv_energy_joules")
    private Double nfvEnergyJoules;

    @Column(name = "nfv_placement_latency_ms")
    private Double nfvPlacementLatencyMs;

    // Derived cross-domain metrics
    @Column(name = "end_to_end_latency_ms")
    private Double endToEndLatencyMs;

    @Column(name = "throughput_mbps_per_cpu_core")
    private Double throughputMbpsPerCpuCore;

    @Column(name = "requests_per_cpu_core")
    private Double requestsPerCpuCore;

    @Column(name = "joules_per_mbit")
    private Double joulesPerMbit;

    @Column(name = "joules_per_1000_requests")
    private Double joulesPer1000Requests;

    @Transient
    @Builder.Default
    @Getter(AccessLevel.NONE)
    @Setter(AccessLevel.NONE)
    @With(AccessLevel.NONE)
    @ToString.Exclude
    private boolean isNew = true;

    public TelemetryDataDTO toDTO() {
        // Get ID of Decision without loading it
        LazyInitializer lazyInitializer = HibernateProxy.extractLazyInitializer(this.decision);
        UUID decisionId = lazyInitializer != null
                ? (UUID) lazyInitializer.getIdentifier()
                : (this.decision != null ? this.decision.getId() : null);

        return TelemetryDataDTO.builder()
                .time(this.time)
                .snapshotId(this.snapshotId)
                .nodeId(this.nodeId)
                .decisionId(decisionId)
                .alignmentRegime(this.alignmentRegime)
                .combinedFaultActive(this.combinedFaultActive)
                .ranScenarioId(this.ranScenarioId)
                .ranSliceType(this.ranSliceType)
                .ranUeId(this.ranUeId)
                .ranThroughputMbps(this.ranThroughputMbps)
                .ranRxMbps(this.ranRxMbps)
                .ranTxMbps(this.ranTxMbps)
                .ranLatencyMs(this.ranLatencyMs)
                .ranLatencyP95Ms(this.ranLatencyP95Ms)
                .ranPacketLossRatio(this.ranPacketLossRatio)
                .ranTrafficLossRatio(this.ranTrafficLossRatio)
                .ranDlBler(this.ranDlBler)
                .ranUlBler(this.ranUlBler)
                .ranPrbUtilization(this.ranPrbUtilization)
                .ranUlNprb(this.ranUlNprb)
                .ranDlMcs(this.ranDlMcs)
                .ranUlMcs(this.ranUlMcs)
                .ranFaultActive(this.ranFaultActive)
                .ranFaultType(this.ranFaultType)
                .ranSlaViolation(this.ranSlaViolation)
                .ranControlEpoch(this.ranControlEpoch)
                .k8sPodCpuPct(this.k8sPodCpuPct)
                .k8sClusterCpuTotal(this.k8sClusterCpuTotal)
                .k8sPodMemoryBytes(this.k8sPodMemoryBytes)
                .k8sClusterMemoryBytesTotal(this.k8sClusterMemoryBytesTotal)
                .k8sRequestLoad(this.k8sRequestLoad)
                .k8sClusterRequestLoadTotal(this.k8sClusterRequestLoadTotal)
                .k8sServiceLatencyMs(this.k8sServiceLatencyMs)
                .k8sServiceLatencyP50Ms(this.k8sServiceLatencyP50Ms)
                .k8sServiceLatencyP90Ms(this.k8sServiceLatencyP90Ms)
                .k8sErrorRate(this.k8sErrorRate)
                .k8sFaultActive(this.k8sFaultActive)
                .k8sFaultType(this.k8sFaultType)
                .k8sClusterCpuCores5m(this.k8sClusterCpuCores5m)
                .nfvSchedulingPolicy(this.nfvSchedulingPolicy)
                .nfvEnergyJoules(this.nfvEnergyJoules)
                .nfvPlacementLatencyMs(this.nfvPlacementLatencyMs)
                .endToEndLatencyMs(this.endToEndLatencyMs)
                .throughputMbpsPerCpuCore(this.throughputMbpsPerCpuCore)
                .requestsPerCpuCore(this.requestsPerCpuCore)
                .joulesPerMbit(this.joulesPerMbit)
                .joulesPer1000Requests(this.joulesPer1000Requests)
                .build();
    }

    @Override
    public @Nullable TelemetryDataId getId() {
        return TelemetryDataId.builder()
                .time(this.time)
                .nodeId(this.nodeId)
                .snapshotId(this.snapshotId)
                .build();
    }

    @Override
    public boolean isNew() {
        return this.isNew;
    }

    @PostLoad
    @PostPersist
    void markNotNew() {
        this.isNew = false;
    }
}
