package telemetran.decider.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import telemetran.decider.model.TelemetryData;
import telemetran.decider.model.TelemetryDataId;

@Repository
public interface TelemetryRepository extends JpaRepository<TelemetryData, TelemetryDataId> {
}
