package telemetran.decider.model;

import jakarta.persistence.FetchType;
import jakarta.persistence.IdClass;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;
import org.hibernate.proxy.HibernateProxy;
import org.hibernate.proxy.LazyInitializer;
import org.junit.jupiter.api.Test;
import telemetran.decider.model.dto.TelemetryDataDTO;
import telemetran.decider.model.enums.Verdict;

import java.lang.reflect.Field;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class TelemetryDataTest {

    private static final class LazyDecisionProxy extends Decision implements HibernateProxy {
        private final LazyInitializer lazyInitializer;

        private LazyDecisionProxy(LazyInitializer lazyInitializer) {
            this.lazyInitializer = lazyInitializer;
        }

        @Override
        public UUID getId() {
            throw new AssertionError("getId() must not be called on an uninitialized lazy proxy");
        }

        @Override
        public Verdict getVerdict() {
            throw new AssertionError("getVerdict() must not be called on an uninitialized lazy proxy");
        }

        @Override
        public String toString() {
            throw new AssertionError("toString() must not be called on an uninitialized lazy proxy");
        }

        @Override
        public Object writeReplace() {
            return this;
        }

        @Override
        public LazyInitializer getHibernateLazyInitializer() {
            return lazyInitializer;
        }
    }

    private TelemetryData buildFullyPopulatedTelemetryData(Decision decision) {
        return TelemetryData.builder()
                .time(Instant.parse("2026-09-02T06:50:25.021989Z"))
                .snapshotId(UUID.fromString("11111111-1111-1111-1111-111111111111"))
                .nodeId("node-ran-01")
                .decision(decision)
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
    void toDTO_withNonLazyDecision_mapsAllFieldsAndRetrievesDecisionIdDirectly() {
        UUID decisionId = UUID.randomUUID();
        Decision decision = Decision.builder()
                .id(decisionId)
                .time(Instant.parse("2026-09-02T06:50:25.021989Z"))
                .snapshotId(UUID.fromString("11111111-1111-1111-1111-111111111111"))
                .verdict(Verdict.NO_ACTION)
                .reasoning(Map.of("source", "heuristic"))
                .build();

        assertThat(HibernateProxy.extractLazyInitializer(decision)).isNull();

        TelemetryData entity = buildFullyPopulatedTelemetryData(decision);
        TelemetryDataDTO dto = entity.toDTO();

        assertThat(dto.getTime()).isEqualTo(entity.getTime());
        assertThat(dto.getSnapshotId()).isEqualTo(entity.getSnapshotId());
        assertThat(dto.getNodeId()).isEqualTo(entity.getNodeId());
        assertThat(dto.getDecisionId()).isEqualTo(decisionId);
        assertThat(dto.getAlignmentRegime()).isEqualTo(entity.getAlignmentRegime());
        assertThat(dto.getCombinedFaultActive()).isEqualTo(entity.getCombinedFaultActive());
        assertThat(dto.getRanScenarioId()).isEqualTo(entity.getRanScenarioId());
        assertThat(dto.getRanSliceType()).isEqualTo(entity.getRanSliceType());
        assertThat(dto.getRanUeId()).isEqualTo(entity.getRanUeId());
        assertThat(dto.getRanThroughputMbps()).isEqualTo(entity.getRanThroughputMbps());
        assertThat(dto.getRanRxMbps()).isEqualTo(entity.getRanRxMbps());
        assertThat(dto.getRanTxMbps()).isEqualTo(entity.getRanTxMbps());
        assertThat(dto.getRanLatencyMs()).isEqualTo(entity.getRanLatencyMs());
        assertThat(dto.getRanLatencyP95Ms()).isEqualTo(entity.getRanLatencyP95Ms());
        assertThat(dto.getRanPacketLossRatio()).isEqualTo(entity.getRanPacketLossRatio());
        assertThat(dto.getRanTrafficLossRatio()).isEqualTo(entity.getRanTrafficLossRatio());
        assertThat(dto.getRanDlBler()).isEqualTo(entity.getRanDlBler());
        assertThat(dto.getRanUlBler()).isEqualTo(entity.getRanUlBler());
        assertThat(dto.getRanPrbUtilization()).isEqualTo(entity.getRanPrbUtilization());
        assertThat(dto.getRanUlNprb()).isEqualTo(entity.getRanUlNprb());
        assertThat(dto.getRanDlMcs()).isEqualTo(entity.getRanDlMcs());
        assertThat(dto.getRanUlMcs()).isEqualTo(entity.getRanUlMcs());
        assertThat(dto.getRanFaultActive()).isEqualTo(entity.getRanFaultActive());
        assertThat(dto.getRanFaultType()).isEqualTo(entity.getRanFaultType());
        assertThat(dto.getRanSlaViolation()).isEqualTo(entity.getRanSlaViolation());
        assertThat(dto.getRanControlEpoch()).isEqualTo(entity.getRanControlEpoch());
        assertThat(dto.getK8sPodCpuPct()).isEqualTo(entity.getK8sPodCpuPct());
        assertThat(dto.getK8sClusterCpuTotal()).isEqualTo(entity.getK8sClusterCpuTotal());
        assertThat(dto.getK8sPodMemoryBytes()).isEqualTo(entity.getK8sPodMemoryBytes());
        assertThat(dto.getK8sClusterMemoryBytesTotal()).isEqualTo(entity.getK8sClusterMemoryBytesTotal());
        assertThat(dto.getK8sRequestLoad()).isEqualTo(entity.getK8sRequestLoad());
        assertThat(dto.getK8sClusterRequestLoadTotal()).isEqualTo(entity.getK8sClusterRequestLoadTotal());
        assertThat(dto.getK8sServiceLatencyMs()).isEqualTo(entity.getK8sServiceLatencyMs());
        assertThat(dto.getK8sServiceLatencyP50Ms()).isEqualTo(entity.getK8sServiceLatencyP50Ms());
        assertThat(dto.getK8sServiceLatencyP90Ms()).isEqualTo(entity.getK8sServiceLatencyP90Ms());
        assertThat(dto.getK8sErrorRate()).isEqualTo(entity.getK8sErrorRate());
        assertThat(dto.getK8sFaultActive()).isEqualTo(entity.getK8sFaultActive());
        assertThat(dto.getK8sFaultType()).isEqualTo(entity.getK8sFaultType());
        assertThat(dto.getK8sClusterCpuCores5m()).isEqualTo(entity.getK8sClusterCpuCores5m());
        assertThat(dto.getNfvSchedulingPolicy()).isEqualTo(entity.getNfvSchedulingPolicy());
        assertThat(dto.getNfvEnergyJoules()).isEqualTo(entity.getNfvEnergyJoules());
        assertThat(dto.getNfvPlacementLatencyMs()).isEqualTo(entity.getNfvPlacementLatencyMs());
        assertThat(dto.getEndToEndLatencyMs()).isEqualTo(entity.getEndToEndLatencyMs());
        assertThat(dto.getThroughputMbpsPerCpuCore()).isEqualTo(entity.getThroughputMbpsPerCpuCore());
        assertThat(dto.getRequestsPerCpuCore()).isEqualTo(entity.getRequestsPerCpuCore());
        assertThat(dto.getJoulesPerMbit()).isEqualTo(entity.getJoulesPerMbit());
        assertThat(dto.getJoulesPer1000Requests()).isEqualTo(entity.getJoulesPer1000Requests());
    }

    @Test
    void toDTO_withLazyLoadedDecisionProxy_extractsIdWithoutInitializingProxy() {
        UUID expectedDecisionId = UUID.randomUUID();
        LazyInitializer lazyInitializer = mock(LazyInitializer.class);
        when(lazyInitializer.getIdentifier()).thenReturn(expectedDecisionId);

        Decision proxy = new LazyDecisionProxy(lazyInitializer);
        assertThat(HibernateProxy.extractLazyInitializer(proxy)).isSameAs(lazyInitializer);

        TelemetryData entity = buildFullyPopulatedTelemetryData(proxy);
        TelemetryDataDTO dto = entity.toDTO();

        assertThat(dto.getDecisionId()).isEqualTo(expectedDecisionId);
        verify(lazyInitializer).getIdentifier();
        verify(lazyInitializer, never()).initialize();
    }

    @Test
    void toDTO_withNullDecision_setsDecisionIdToNull() {
        TelemetryData entity = buildFullyPopulatedTelemetryData(null);

        TelemetryDataDTO dto = entity.toDTO();

        assertThat(dto.getDecisionId()).isNull();
        assertThat(dto.getNodeId()).isEqualTo("node-ran-01");
    }

    @Test
    void toString_excludesLazyDecisionProxy() {
        LazyInitializer lazyInitializer = mock(LazyInitializer.class);
        Decision proxy = new LazyDecisionProxy(lazyInitializer);
        TelemetryData entity = buildFullyPopulatedTelemetryData(proxy);

        String rendered = entity.toString();

        assertThat(rendered).contains("nodeId=node-ran-01");
        assertThat(rendered).doesNotContain("decision=");
        verify(lazyInitializer, never()).initialize();
    }

    @Test
    void withCreatesCopyWithoutMutatingOriginal() {
        TelemetryData original = buildFullyPopulatedTelemetryData(null);
        TelemetryData copy = original.withNodeId("node-ran-02");

        assertThat(copy).isNotSameAs(original);
        assertThat(original.getNodeId()).isEqualTo("node-ran-01");
        assertThat(copy.getNodeId()).isEqualTo("node-ran-02");
    }

    @Test
    void jpaAnnotationsMatchTelemetryTableSchema() throws NoSuchFieldException {
        Table table = TelemetryData.class.getAnnotation(Table.class);
        assertThat(table).isNotNull();
        assertThat(table.name()).isEqualTo("telemetry");

        IdClass idClass = TelemetryData.class.getAnnotation(IdClass.class);
        assertThat(idClass).isNotNull();
        assertThat(idClass.value()).isEqualTo(TelemetryDataId.class);

        Field decisionField = TelemetryData.class.getDeclaredField("decision");
        OneToOne oneToOne = decisionField.getAnnotation(OneToOne.class);
        assertThat(oneToOne).isNotNull();
        assertThat(oneToOne.fetch()).isEqualTo(FetchType.LAZY);

        JoinColumn joinColumn = decisionField.getAnnotation(JoinColumn.class);
        assertThat(joinColumn).isNotNull();
        assertThat(joinColumn.name()).isEqualTo("decision_id");
    }

    @Test
    void isNew_defaultsToTrueAndFlipsToFalseAfterLifecycleCallback() {
        TelemetryData entity = buildFullyPopulatedTelemetryData(null);

        assertThat(entity.isNew()).isTrue();
        assertThat(entity.getId()).isEqualTo(
                new TelemetryDataId(entity.getTime(), entity.getSnapshotId(), entity.getNodeId())
        );

        entity.markNotNew();

        assertThat(entity.isNew()).isFalse();
        assertThat(entity.withNodeId("node-ran-02").isNew()).isFalse();
    }
}
