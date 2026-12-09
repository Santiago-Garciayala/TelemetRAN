package telemetran.decider.model.dto;

import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;
import telemetran.decider.model.TelemetryData;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

import java.time.Instant;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class TelemetryDataDTOTest {

    private final JsonMapper jsonMapper = JsonMapper.builder().build();

    private TelemetryDataDTO buildSampleDTO() {
        return TelemetryDataDTO.builder()
                .time(Instant.parse("2026-09-02T06:50:25.021989Z"))
                .snapshotId(UUID.fromString("11111111-1111-1111-1111-111111111111"))
                .nodeId("node-ran-01")
                .decisionId(UUID.fromString("22222222-2222-2222-2222-222222222222"))
                .alignmentRegime("high_load")
                .combinedFaultActive(true)
                .ranScenarioId("peak")
                .ranSliceType("eMBB")
                .ranUeId("ue1")
                .ranThroughputMbps(60.49)
                .ranRxMbps(60.49)
                .ranTxMbps(0.30)
                .ranLatencyMs(1954.0)
                .ranLatencyP95Ms(1958.0)
                .ranPacketLossRatio(0.01)
                .ranTrafficLossRatio(0.925)
                .ranDlBler(0.02)
                .ranUlBler(0.02349)
                .ranPrbUtilization(0.132)
                .ranUlNprb(14.0)
                .ranDlMcs(28.0)
                .ranUlMcs(28.0)
                .ranFaultActive(false)
                .ranFaultType("none")
                .ranSlaViolation(true)
                .ranControlEpoch(165)
                .k8sPodCpuPct(99.96)
                .k8sClusterCpuTotal(166.66)
                .k8sPodMemoryBytes(44052480.0)
                .k8sClusterMemoryBytesTotal(448729088.0)
                .k8sRequestLoad(313.845)
                .k8sClusterRequestLoadTotal(1545.693)
                .k8sServiceLatencyMs(11.47)
                .k8sServiceLatencyP50Ms(9.5)
                .k8sServiceLatencyP90Ms(18.2)
                .k8sErrorRate(0.0)
                .k8sFaultActive(true)
                .k8sFaultType("cpu")
                .k8sClusterCpuCores5m(1.461371)
                .nfvSchedulingPolicy("Fastest-fit")
                .nfvEnergyJoules(37.868775)
                .nfvPlacementLatencyMs(6.247835)
                .endToEndLatencyMs(1971.724648)
                .throughputMbpsPerCpuCore(41.393051)
                .requestsPerCpuCore(1057.700301)
                .joulesPerMbit(0.626027)
                .joulesPer1000Requests(24.499545)
                .build();
    }

    @Test
    void serializesAllFieldsToExpectedSnakeCaseJsonKeys() {
        TelemetryDataDTO dto = buildSampleDTO();

        String json = jsonMapper.writeValueAsString(dto);
        JsonNode root = jsonMapper.readTree(json);

        Set<String> expectedKeys = Set.of(
                "time",
                "snapshot_id",
                "node_id",
                "decision_id",
                "alignment_regime",
                "combined_fault_active",
                "ran_scenario_id",
                "ran_slice_type",
                "ran_ue_id",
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
                "k8s_cluster_cpu_cores_5m",
                "nfv_scheduling_policy",
                "nfv_energy_joules",
                "nfv_placement_latency_ms",
                "end_to_end_latency_ms",
                "throughput_mbps_per_cpu_core",
                "requests_per_cpu_core",
                "joules_per_mbit",
                "joules_per_1000_requests"
        );

        assertThat(root.propertyNames()).containsExactlyInAnyOrderElementsOf(expectedKeys);
        assertThat(root.get("k8s_cluster_cpu_cores_5m").asDouble()).isEqualTo(1.461371);
        assertThat(root.get("joules_per_1000_requests").asDouble()).isEqualTo(24.499545);
    }

    @Test
    void deserializesSnakeCaseJsonIncludingExplicitJsonPropertyFields() {
        TelemetryDataDTO original = buildSampleDTO();
        String json = jsonMapper.writeValueAsString(original);

        TelemetryDataDTO deserialized = jsonMapper.readValue(json, TelemetryDataDTO.class);

        assertThat(deserialized).isEqualTo(original);
    }

    @Test
    void deserializesPartialPayloadWithNullOptionalFields() {
        String json = """
                {
                  "time": "2026-09-02T06:50:25.021989Z",
                  "snapshot_id": "11111111-1111-1111-1111-111111111111",
                  "node_id": "node-edge-01",
                  "k8s_cluster_cpu_cores_5m": 0.75,
                  "joules_per_1000_requests": 19.25
                }
                """;

        TelemetryDataDTO dto = jsonMapper.readValue(json, TelemetryDataDTO.class);

        assertThat(dto.getTime()).isEqualTo(Instant.parse("2026-09-02T06:50:25.021989Z"));
        assertThat(dto.getSnapshotId()).isEqualTo(UUID.fromString("11111111-1111-1111-1111-111111111111"));
        assertThat(dto.getNodeId()).isEqualTo("node-edge-01");
        assertThat(dto.getDecisionId()).isNull();
        assertThat(dto.getK8sClusterCpuCores5m()).isEqualTo(0.75);
        assertThat(dto.getJoulesPer1000Requests()).isEqualTo(19.25);
        assertThat(dto.getRanThroughputMbps()).isNull();
    }

    @Test
    void equalsAndWithBehaveAsExpected() {
        TelemetryDataDTO dto1 = buildSampleDTO();
        TelemetryDataDTO dto2 = buildSampleDTO();
        TelemetryDataDTO modified = dto1.withNodeId("node-ran-02");

        assertThat(dto1).isEqualTo(dto2);
        assertThat(dto1.hashCode()).isEqualTo(dto2.hashCode());
        assertThat(modified).isNotEqualTo(dto1);
        assertThat(dto1.getNodeId()).isEqualTo("node-ran-01");
        assertThat(modified.getNodeId()).isEqualTo("node-ran-02");
    }

    @Test
    void toEntity_mapsAllFieldsAndLeavesDecisionNull() {
        TelemetryDataDTO dto = buildSampleDTO();

        TelemetryData entity = dto.toEntity();

        assertThat(entity.getDecision()).isNull();
        assertThat(entity.toDTO()).isEqualTo(dto.withDecisionId(null));
    }

    @Test
    void validation_passesWhenRequiredKeysArePresentAndFailsWhenMissingOrBlank() {
        try (var factory = Validation.buildDefaultValidatorFactory()) {
            Validator validator = factory.getValidator();

            assertThat(validator.validate(buildSampleDTO())).isEmpty();

            TelemetryDataDTO invalid = TelemetryDataDTO.builder()
                    .time(null)
                    .snapshotId(null)
                    .nodeId("   ")
                    .build();

            Set<ConstraintViolation<TelemetryDataDTO>> violations = validator.validate(invalid);
            assertThat(violations)
                    .extracting(v -> v.getPropertyPath().toString())
                    .containsExactlyInAnyOrder("time", "snapshotId", "nodeId");
        }
    }
}
