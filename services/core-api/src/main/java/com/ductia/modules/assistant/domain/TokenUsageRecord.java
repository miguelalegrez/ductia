package com.ductia.modules.assistant.domain;

import java.time.Instant;

// NOTE(learning-es): Registro inmutable de consumo FinOps por cada llamada al LLM.
// Permite auditar el margen real por tenant, plano/crédito y funcionalidad (ADR-0001).
public record TokenUsageRecord(
        String tenantId,
        String planId,
        String feature,
        String model,
        int promptTokens,
        int completionTokens,
        int totalTokens,
        double estimatedCostEur,
        Instant recordedAt
) {}
