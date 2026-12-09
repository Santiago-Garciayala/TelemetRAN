package telemetran.decider.controller;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import telemetran.decider.model.dto.TelemetryDataDTO;
import telemetran.decider.service.TelemetryService;

@RestController
@RequestMapping("/telemetry")
@RequiredArgsConstructor
public class TelemetryController {
    private final TelemetryService telemetryService;

    @PostMapping
    public TelemetryDataDTO consumeTelemetry(@Valid @RequestBody TelemetryDataDTO data) {
        return telemetryService.processTelemetry(data);
    }
}