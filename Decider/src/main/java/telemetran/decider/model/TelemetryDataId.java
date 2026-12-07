package telemetran.decider.model;

import lombok.*;

import java.io.Serializable;
import java.time.Instant;
import java.util.UUID;

@Getter
@Setter
@With
@NoArgsConstructor
@AllArgsConstructor
@Builder
@EqualsAndHashCode
public class TelemetryDataId implements Serializable {
    private Instant time;
    private UUID snapshotId;
    private String nodeId;
}
