package telemetran.decider.model;

import jakarta.persistence.Column;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import org.junit.jupiter.api.Test;
import telemetran.decider.model.enums.Verdict;

import java.lang.reflect.Field;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class DecisionTest {

    @Test
    void builderAndAccessorsPopulateAllFields() {
        UUID id = UUID.randomUUID();
        Instant time = Instant.parse("2026-09-02T06:50:25.021989Z");
        UUID snapshotId = UUID.randomUUID();
        Map<String, Object> reasoning = Map.of("rule", "default", "score", 0.95);

        Decision decision = Decision.builder()
                .id(id)
                .time(time)
                .snapshotId(snapshotId)
                .verdict(Verdict.NO_ACTION)
                .reasoning(reasoning)
                .build();

        assertThat(decision.getId()).isEqualTo(id);
        assertThat(decision.getTime()).isEqualTo(time);
        assertThat(decision.getSnapshotId()).isEqualTo(snapshotId);
        assertThat(decision.getVerdict()).isEqualTo(Verdict.NO_ACTION);
        assertThat(decision.getReasoning()).containsExactlyInAnyOrderEntriesOf(reasoning);
    }

    @Test
    void withCreatesModifiedCopyWithoutMutatingOriginal() {
        UUID originalSnapshotId = UUID.randomUUID();
        UUID updatedSnapshotId = UUID.randomUUID();

        Decision original = Decision.builder()
                .id(UUID.randomUUID())
                .time(Instant.now())
                .snapshotId(originalSnapshotId)
                .verdict(Verdict.NO_ACTION)
                .reasoning(Map.of("reason", "initial"))
                .build();

        Decision updated = original.withSnapshotId(updatedSnapshotId)
                .withReasoning(Map.of("reason", "updated"));

        assertThat(updated).isNotSameAs(original);
        assertThat(original.getSnapshotId()).isEqualTo(originalSnapshotId);
        assertThat(original.getReasoning()).containsEntry("reason", "initial");
        assertThat(updated.getSnapshotId()).isEqualTo(updatedSnapshotId);
        assertThat(updated.getReasoning()).containsEntry("reason", "updated");
        assertThat(updated.getId()).isEqualTo(original.getId());
    }

    @Test
    void jpaAnnotationsMatchDecisionsTableSchema() throws NoSuchFieldException {
        Table table = Decision.class.getAnnotation(Table.class);
        assertThat(table).isNotNull();
        assertThat(table.name()).isEqualTo("decisions");

        Field idField = Decision.class.getDeclaredField("id");
        assertThat(idField.isAnnotationPresent(Id.class)).isTrue();
        GeneratedValue generatedValue = idField.getAnnotation(GeneratedValue.class);
        assertThat(generatedValue).isNotNull();
        assertThat(generatedValue.strategy()).isEqualTo(GenerationType.UUID);
        Column idCol = idField.getAnnotation(Column.class);
        assertThat(idCol.name()).isEqualTo("id");
        assertThat(idCol.nullable()).isFalse();
        assertThat(idCol.updatable()).isFalse();

        Field timeField = Decision.class.getDeclaredField("time");
        Column timeCol = timeField.getAnnotation(Column.class);
        assertThat(timeCol.name()).isEqualTo("time");
        assertThat(timeCol.nullable()).isFalse();

        Field snapshotIdField = Decision.class.getDeclaredField("snapshotId");
        Column snapshotCol = snapshotIdField.getAnnotation(Column.class);
        assertThat(snapshotCol.name()).isEqualTo("snapshot_id");
        assertThat(snapshotCol.nullable()).isFalse();

        Field verdictField = Decision.class.getDeclaredField("verdict");
        Enumerated enumerated = verdictField.getAnnotation(Enumerated.class);
        assertThat(enumerated).isNotNull();
        assertThat(enumerated.value()).isEqualTo(EnumType.STRING);
        Column verdictCol = verdictField.getAnnotation(Column.class);
        assertThat(verdictCol.name()).isEqualTo("verdict");
        assertThat(verdictCol.nullable()).isFalse();

        Field reasoningField = Decision.class.getDeclaredField("reasoning");
        JdbcTypeCode jdbcTypeCode = reasoningField.getAnnotation(JdbcTypeCode.class);
        assertThat(jdbcTypeCode).isNotNull();
        assertThat(jdbcTypeCode.value()).isEqualTo(SqlTypes.JSON);
        Column reasoningCol = reasoningField.getAnnotation(Column.class);
        assertThat(reasoningCol.name()).isEqualTo("reasoning");
        assertThat(reasoningCol.columnDefinition()).isEqualTo("jsonb");
    }
}
