package telemetran.decider.service;

import jakarta.transaction.Transactional;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import telemetran.decider.model.Decision;
import telemetran.decider.model.TelemetryData;
import telemetran.decider.model.dto.TelemetryDataDTO;
import telemetran.decider.repository.TelemetryRepository;

@Service
@RequiredArgsConstructor
public class TelemetryService {
    private final TelemetryRepository telemetryRepo;
    private final DecisionService decisionService;

    @Transactional
    public TelemetryDataDTO processTelemetry(TelemetryDataDTO data) {
        TelemetryData telemetryData = data.toEntity();

        // this will be async in the future
        Decision decision = decisionService.decide(telemetryData);
        telemetryData.setDecision(decision);

        TelemetryData saved = telemetryRepo.save(telemetryData);
        return saved.toDTO();
    }
}
