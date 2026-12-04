package telemetran.decider.deciders;

import telemetran.decider.model.TelemetryData;
import telemetran.decider.model.enums.Verdict;

import static telemetran.decider.model.enums.Verdict.NO_ACTION;

public class ReinforcementLearningDecider implements Decider {

    @Override
    public Verdict decide(TelemetryData data) {
        return NO_ACTION;
    }
}
