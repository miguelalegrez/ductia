package com.ductia.modules.radiant.domain;

// NOTE(learning-es): Value Object inmutable (`record` de Java 21) con las curvas reales
// de ensayo de laboratorio (EN 14037 calefacción / EN 14240 refrigeración) y pérdida de carga.
public record PanelSpec(
        PanelType type,
        double lengthM,
        double widthM,
        double heatingK,
        double heatingN,
        double coolingK,
        double coolingN,
        double dpK,
        double dpExponent,
        String dxfLayer,
        String labReportRef
) {
    public double areaM2() {
        return Math.round(lengthM * widthM * 10_000.0) / 10_000.0;
    }

    public double heatingWPerM2(double meanWaterC, double ambientC) {
        double deltaT = meanWaterC - ambientC;
        if (deltaT <= 0.0) {
            return 0.0;
        }
        return Math.round(heatingK * Math.pow(deltaT, heatingN) * 100.0) / 100.0;
    }

    public double coolingWPerM2(double meanWaterC, double ambientC) {
        double deltaTheta = ambientC - meanWaterC;
        if (deltaTheta <= 0.0) {
            return 0.0;
        }
        return Math.round(coolingK * Math.pow(deltaTheta, coolingN) * 100.0) / 100.0;
    }

    public double pressureDropPa(double massFlowKgH) {
        if (massFlowKgH < 0.0) {
            throw new IllegalArgumentException("massFlowKgH must be >= 0");
        }
        if (massFlowKgH == 0.0) {
            return 0.0;
        }
        return Math.round(dpK * Math.pow(massFlowKgH, dpExponent) * 10.0) / 10.0;
    }
}
