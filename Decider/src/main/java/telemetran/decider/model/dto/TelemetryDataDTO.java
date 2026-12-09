package telemetran.decider.model.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.*;
import telemetran.decider.model.TelemetryData;
import tools.jackson.databind.PropertyNamingStrategies;
import tools.jackson.databind.annotation.JsonNaming;

import java.time.Instant;
import java.util.UUID;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
@With
@ToString
@EqualsAndHashCode
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class TelemetryDataDTO {
    @NotNull(message = "time is required")
    private Instant time;

    @NotNull(message = "snapshot_id is required")
    private UUID snapshotId;

    @NotBlank(message = "node_id is required")
    private String nodeId;
    private UUID decisionId;
    private String alignmentRegime;
    private Boolean combinedFaultActive;
    private String ranScenarioId;
    private String ranSliceType;
    private String ranUeId;
    private Double ranThroughputMbps;
    private Double ranRxMbps;
    private Double ranTxMbps;
    private Double ranLatencyMs;
    private Double ranLatencyP95Ms;
    private Double ranPacketLossRatio;
    private Double ranTrafficLossRatio;
    private Double ranDlBler;
    private Double ranUlBler;
    private Double ranPrbUtilization;
    private Double ranUlNprb;
    private Double ranDlMcs;
    private Double ranUlMcs;
    private Boolean ranFaultActive;
    private String ranFaultType;
    private Boolean ranSlaViolation;
    private Integer ranControlEpoch;
    private Double k8sPodCpuPct;
    private Double k8sClusterCpuTotal;
    private Double k8sPodMemoryBytes;
    private Double k8sClusterMemoryBytesTotal;
    private Double k8sRequestLoad;
    private Double k8sClusterRequestLoadTotal;
    private Double k8sServiceLatencyMs;
    private Double k8sServiceLatencyP50Ms;
    private Double k8sServiceLatencyP90Ms;
    private Double k8sErrorRate;
    private Boolean k8sFaultActive;
    private String k8sFaultType;
    @JsonProperty("k8s_cluster_cpu_cores_5m")
    private Double k8sClusterCpuCores5m;
    private String nfvSchedulingPolicy;
    private Double nfvEnergyJoules;
    private Double nfvPlacementLatencyMs;
    private Double endToEndLatencyMs;
    private Double throughputMbpsPerCpuCore;
    private Double requestsPerCpuCore;
    private Double joulesPerMbit;
    @JsonProperty("joules_per_1000_requests")
    private Double joulesPer1000Requests;

    public TelemetryData toEntity() {
        return TelemetryData.builder()
                .time(this.time)
                .snapshotId(this.snapshotId)
                .nodeId(this.nodeId)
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
}
