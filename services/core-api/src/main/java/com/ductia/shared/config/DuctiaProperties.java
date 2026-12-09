package com.ductia.shared.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "ductia")
public record DuctiaProperties(
        String version,
        CadWorkerConfig cadWorker,
        SecurityConfig security,
        FinOpsConfig finops
) {
    public record CadWorkerConfig(String baseUrl, int timeoutSeconds) {}

    public record SecurityConfig(long maxDxfSizeBytes) {}

    public record FinOpsConfig(
            double maxCostPerRequestEur,
            double maxCostPerPlanEur,
            double maxCostPerTenantMonthEur,
            int maxAgentSteps,
            double inputEurPerMillionTokens,
            double outputEurPerMillionTokens,
            String defaultModel
    ) {}
}
