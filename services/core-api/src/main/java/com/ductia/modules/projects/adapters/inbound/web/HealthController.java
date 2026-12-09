package com.ductia.modules.projects.adapters.inbound.web;

import com.ductia.modules.assistant.ports.LlmGatewayPort;
import com.ductia.modules.projects.ports.CadWorkerPort;
import com.ductia.shared.config.DuctiaProperties;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HealthController {

    private final DuctiaProperties properties;
    private final CadWorkerPort cadWorker;
    private final LlmGatewayPort llmGateway;

    public HealthController(
            DuctiaProperties properties,
            CadWorkerPort cadWorker,
            LlmGatewayPort llmGateway
    ) {
        this.properties = properties;
        this.cadWorker = cadWorker;
        this.llmGateway = llmGateway;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of(
                "status", "ok",
                "service", "ductia-core-api",
                "version", properties.version(),
                "cadWorker", cadWorker.isHealthy() ? "up" : "down",
                "llmEnabled", llmGateway.isConfigured()
        );
    }
}
