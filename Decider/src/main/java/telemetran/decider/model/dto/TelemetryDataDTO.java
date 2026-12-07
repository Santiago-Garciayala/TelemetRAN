package telemetran.decider.model.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.*;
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
    private Instant time;
    private UUID snapshotId;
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
}
