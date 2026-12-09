package com.ductia.modules.assistant.domain;

import com.ductia.shared.error.BudgetExceededException;

// NOTE(learning-es): Política FinOps de 3 niveles (ADR-0001). Impide que un bucle defectuoso
// o un usuario abusivo queme tu presupuesto de API de Google Gemini por encima del crédito cobrado.
public record TokenBudgetPolicy(
        double maxCostPerRequestEur,
        double maxCostPerPlanEur,
        double maxCostPerTenantMonthEur,
        double inputEurPerMillionTokens,
        double outputEurPerMillionTokens
) {
    public void verifyBeforeCall(double currentPlanSpentEur, double currentTenantSpentEur) {
        if (currentPlanSpentEur >= maxCostPerPlanEur) {
            throw new BudgetExceededException(String.format(
                    "Plan LLM budget cap reached (%.4f € / %.2f € limit).",
                    currentPlanSpentEur, maxCostPerPlanEur));
        }
        if (currentTenantSpentEur >= maxCostPerTenantMonthEur) {
            throw new BudgetExceededException(String.format(
                    "Monthly tenant LLM budget cap reached (%.4f € / %.2f € limit).",
                    currentTenantSpentEur, maxCostPerTenantMonthEur));
        }
    }

    public double estimateCostEur(int promptTokens, int completionTokens) {
        double inCost = (Math.max(0, promptTokens) / 1_000_000.0) * inputEurPerMillionTokens;
        double outCost = (Math.max(0, completionTokens) / 1_000_000.0) * outputEurPerMillionTokens;
        return Math.round((inCost + outCost) * 1_000_000.0) / 1_000_000.0;
    }

    public void verifyRequestCost(double requestCostEur) {
        if (requestCostEur > maxCostPerRequestEur) {
            throw new BudgetExceededException(String.format(
                    "Single request cost (%.4f €) exceeded hard cap (%.2f €).",
                    requestCostEur, maxCostPerRequestEur));
        }
    }
}
