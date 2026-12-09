package telemetran.decider.service;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import telemetran.decider.deciders.Decider;
import telemetran.decider.model.Decision;
import telemetran.decider.model.TelemetryData;
import telemetran.decider.model.enums.Verdict;
import telemetran.decider.repository.DecisionRepository;

import java.time.Instant;
import java.util.HashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class DecisionService {
    private final Decider decider;
    private final DecisionRepository decisionRepo;

    public Decision decide(TelemetryData data) {
        // TODO: make decision asynchronous when its implemented
        Verdict verdict = decider.decide(data);
        Map<String, Object> reasoningJson = determineReasoning(verdict, data);

        Decision decision = Decision.builder()
                .verdict(verdict)
                .reasoning(reasoningJson)
                .snapshotId(data.getSnapshotId())
                .time(Instant.now())
                .build();

        return decisionRepo.save(decision);
    }

    // TODO
    private Map<String, Object> determineReasoning(Verdict verdict, TelemetryData data) {
        return new HashMap<>();
    }
}
