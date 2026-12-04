package telemetran.decider.deciders;

import telemetran.decider.model.TelemetryData;
import telemetran.decider.model.enums.Verdict;

public interface Decider {
    Verdict decide(TelemetryData data);
}
