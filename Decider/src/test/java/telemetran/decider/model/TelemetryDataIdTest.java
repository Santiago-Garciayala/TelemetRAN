package telemetran.decider.model;

import jakarta.persistence.Id;
import org.junit.jupiter.api.Test;

import java.io.Serializable;
import java.lang.reflect.Field;
import java.time.Instant;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class TelemetryDataIdTest {

    @Test
    void equalsAndHashCodeMatchForIdenticalCompositeKeys() {
        Instant time = Instant.parse("2026-09-02T06:50:25.021989Z");
        UUID snapshotId = UUID.randomUUID();
        String nodeId = "node-1";

        TelemetryDataId key1 = new TelemetryDataId(time, snapshotId, nodeId);
        TelemetryDataId key2 = new TelemetryDataId(time, snapshotId, nodeId);

        assertThat(key1).isEqualTo(key2);
        assertThat(key1.hashCode()).isEqualTo(key2.hashCode());
    }

    @Test
    void equalsReturnsFalseWhenAnyKeyComponentDiffers() {
        Instant time = Instant.parse("2026-09-02T06:50:25.021989Z");
        UUID snapshotId = UUID.randomUUID();
        String nodeId = "node-1";

        TelemetryDataId base = new TelemetryDataId(time, snapshotId, nodeId);

        assertThat(base).isNotEqualTo(new TelemetryDataId(time.plusSeconds(1), snapshotId, nodeId));
        assertThat(base).isNotEqualTo(new TelemetryDataId(time, UUID.randomUUID(), nodeId));
        assertThat(base).isNotEqualTo(new TelemetryDataId(time, snapshotId, "node-2"));
    }

    @Test
    void satisfiesJpaIdClassRequirements() throws NoSuchMethodException, NoSuchFieldException {
        assertThat(Serializable.class).isAssignableFrom(TelemetryDataId.class);
        assertThat(TelemetryDataId.class.getConstructor()).isNotNull();

        for (Field idField : TelemetryDataId.class.getDeclaredFields()) {
            Field entityField = TelemetryData.class.getDeclaredField(idField.getName());
            assertThat(entityField.isAnnotationPresent(Id.class)).isTrue();
            assertThat(entityField.getType()).isEqualTo(idField.getType());
        }
    }
}
