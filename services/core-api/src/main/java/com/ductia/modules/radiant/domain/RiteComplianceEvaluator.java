package com.ductia.modules.radiant.domain;

import java.util.List;

// NOTE(learning-es): Evaluador determinista de normativa española vigente del BOE
// (RITE RD 1027/2007 consolidado + fórmula de Magnus). 100 % Java puro, 0 tokens LLM,
// auditable y testeable en milisegundos con JUnit 5.
public final class RiteComplianceEvaluator {

    public static final double MAX_ACTIVE_AREA_PER_CIRCUIT_M2 = 12.0;

    private RiteComplianceEvaluator() {}

    public static double computeDewPointC(double tempC, double relativeHumidityPct) {
        if (relativeHumidityPct < 1.0 || relativeHumidityPct > 100.0) {
            throw new IllegalArgumentException("relativeHumidityPct must be in [1, 100]");
        }
        double a = 17.625;
        double b = 243.04;
        double gamma = (a * tempC) / (b + tempC) + Math.log(relativeHumidityPct / 100.0);
        return Math.round(((b * gamma) / (a - gamma)) * 100.0) / 100.0;
    }

    public static EvaluationResult evaluate(
            double summerAmbientC,
            double summerRhPct,
            double summerSupplyWaterC,
            double winterAmbientC,
            double totalHeatingW,
            double totalCoolingW,
            double maxCircuitAreaM2,
            int totalCircuits
    ) {
        double dewPointC = computeDewPointC(summerAmbientC, summerRhPct);
        double marginK = Math.round((summerSupplyWaterC - dewPointC) * 100.0) / 100.0;

        ComplianceStatus condStatus;
        String condDetail;
        if (marginK <= 0.0) {
            condStatus = ComplianceStatus.ALERT;
            condDetail = String.format(
                    "Riesgo directo de condensación: impulsión (%.1f °C) ≤ rocío (%.2f °C a %.1f °C / %.0f %% HR).",
                    summerSupplyWaterC, dewPointC, summerAmbientC, summerRhPct);
        } else if (marginK < 1.5) {
            condStatus = ComplianceStatus.WARNING;
            condDetail = String.format(
                    "Margen estrecho (%.2f K): impulsión %.1f °C vs rocío %.2f °C. Imprescindible sonda de rocío + deshumidificador.",
                    marginK, summerSupplyWaterC, dewPointC);
        } else {
            condStatus = ComplianceStatus.OK;
            condDetail = String.format(
                    "Margen seguro (%.2f K): impulsión %.1f °C > rocío %.2f °C.",
                    marginK, summerSupplyWaterC, dewPointC);
        }

        double peakKw = Math.round((Math.max(totalHeatingW, totalCoolingW) / 1000.0) * 100.0) / 100.0;
        ComplianceStatus docStatus = peakKw > 70.0 ? ComplianceStatus.WARNING : ComplianceStatus.OK;
        String docDetail;
        if (peakKw > 70.0) {
            docDetail = String.format("Potencia pico %.2f kW (> 70 kW): requiere Proyecto Técnico (RITE art. 15.1 a).", peakKw);
        } else if (peakKw >= 5.0) {
            docDetail = String.format("Potencia pico %.2f kW (5–70 kW): requiere Memoria Técnica (RITE art. 15.1 b).", peakKw);
        } else {
            docDetail = String.format("Potencia pico %.2f kW (< 5 kW): exenta de proyecto/memoria RITE art. 15.", peakKw);
        }

        ComplianceStatus balStatus = maxCircuitAreaM2 <= MAX_ACTIVE_AREA_PER_CIRCUIT_M2
                ? ComplianceStatus.OK
                : ComplianceStatus.ALERT;

        List<NormativeCheck> checks = List.of(
                new NormativeCheck("RITE-CONDENSATION", "Control de punto de rocío", condStatus,
                        "RITE IT 1.1.4.1.2 (Tabla 1.4.1.1) + Magnus", condDetail),
                new NormativeCheck("RITE-COMFORT", "Condiciones interiores de cálculo", ComplianceStatus.OK,
                        "RITE IT 1.1.4.1.2 (Tabla 1.4.1.1)",
                        String.format("Diseño %.1f °C inv / %.1f °C ver / %.0f %% HR (criterio conservador RKS).",
                                winterAmbientC, summerAmbientC, summerRhPct)),
                new NormativeCheck("RITE-INSULATION", "Aislamiento de tuberías en falso techo", ComplianceStatus.WARNING,
                        "RITE IT 1.2.4.2.1 (Tablas 1.2.4.2.1 y 1.2.4.2.3)",
                        "Tubería Ø20 servicio calor/frío: espesor mín. 25 mm (λ 0,040 W/mK) + barrera de vapor."),
                new NormativeCheck("RITE-BALANCING", "Equilibrado hidráulico por vía", balStatus,
                        "RITE IT 1.2.4.2.7 + IT 1.2.4.3.1",
                        String.format("%d vía(s); máx. %.2f m²/vía (límite ≤ 12,0 m²). Caudalímetro + termostato por estancia.",
                                totalCircuits, maxCircuitAreaM2)),
                new NormativeCheck("RITE-DOCS", "Documentación administrativa exigible", docStatus,
                        "RITE Art. 15 (RD 1027/2007 consolidado)", docDetail)
        );
        return new EvaluationResult(dewPointC, checks);
    }

    public record EvaluationResult(double dewPointC, List<NormativeCheck> checks) {}
}
