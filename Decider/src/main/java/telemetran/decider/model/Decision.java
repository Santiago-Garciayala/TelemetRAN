package telemetran.decider.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import telemetran.decider.model.enums.Verdict;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

@Entity
@Table(name = "decisions")
@Getter
@Setter
@With
@NoArgsConstructor
@AllArgsConstructor
@Builder
@ToString
public class Decision {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "time", nullable = false)
    private Instant time;

    @Column(name = "snapshot_id", nullable = false)
    private UUID snapshotId;

    @Enumerated(EnumType.STRING)
    @Column(name = "verdict", nullable = false)
    private Verdict verdict;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "reasoning", columnDefinition = "jsonb")
    private Map<String, Object> reasoning;
}
