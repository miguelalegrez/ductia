package com.ductia.modules.projects.domain;

import java.util.List;

// NOTE(learning-es): Resumen compacto y anonimizado del plano (< 2.000 tokens).
// Se guarda en `core-api` para que Spring AI ("Habla con el plano") nunca reciba el archivo .dxf
// crudo ni cajetines con datos personales (regla de seguridad y FinOps del ADR-0001).
public record PlanContextSummary(
        String planId,
        String tenantId,
        String sourceName,
        String effectiveUnits,
        int roomCount,
        double totalAreaM2,
        Double totalActiveAreaM2,
        Double globalActiveRatioPct,
        Integer totalPanels,
        Integer totalCircuits,
        Double totalHeatingW,
        Double totalCoolingW,
        Double dewPointC,
        List<String> roomSummaries,
        List<String> warnings
) {
    public String toCompactPromptContext() {
        StringBuilder sb = new StringBuilder();
        sb.append("Plan: ").append(sourceName)
                .append(" | Units: ").append(effectiveUnits)
                .append(" | Rooms: ").append(roomCount)
                .append(" | Total area: ").append(totalAreaM2).append(" m2\n");
        if (totalActiveAreaM2 != null) {
            sb.append(String.format(
                    "Radiant Design: active=%.2f m2 (%.1f%%), panels=%d, circuits=%d, heating=%.0f W, cooling=%.0f W, dewPoint=%.2f C%n",
                    totalActiveAreaM2,
                    globalActiveRatioPct != null ? globalActiveRatioPct : 0.0,
                    totalPanels != null ? totalPanels : 0,
                    totalCircuits != null ? totalCircuits : 0,
                    totalHeatingW != null ? totalHeatingW : 0.0,
                    totalCoolingW != null ? totalCoolingW : 0.0,
                    dewPointC != null ? dewPointC : 0.0
            ));
        }
        if (roomSummaries != null && !roomSummaries.isEmpty()) {
            sb.append("Rooms:\n");
            roomSummaries.stream().limit(25).forEach(r -> sb.append(" - ").append(r).append('\n'));
        }
        if (warnings != null && !warnings.isEmpty()) {
            sb.append("Warnings:\n");
            warnings.stream().limit(10).forEach(w -> sb.append(" - ").append(w).append('\n'));
        }
        return sb.toString();
    }
}
