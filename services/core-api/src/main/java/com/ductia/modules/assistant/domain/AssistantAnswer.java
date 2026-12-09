package com.ductia.modules.assistant.domain;

public record AssistantAnswer(
        String planId,
        String answer,
        String model,
        boolean llmEnabled,
        int promptTokens,
        int completionTokens,
        int totalTokens,
        double requestCostEur,
        double planSpentEur,
        double planBudgetLimitEur
) {}
