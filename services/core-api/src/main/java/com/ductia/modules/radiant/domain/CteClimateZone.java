package com.ductia.modules.radiant.domain;

public enum CteClimateZone {
    A(35.0, 60.0),
    B(45.0, 55.0),
    C(55.0, 50.0),
    D(65.0, 45.0),
    E(75.0, 40.0);

    private final double predesignHeatingWPerM2;
    private final double predesignCoolingWPerM2;

    CteClimateZone(double predesignHeatingWPerM2, double predesignCoolingWPerM2) {
        this.predesignHeatingWPerM2 = predesignHeatingWPerM2;
        this.predesignCoolingWPerM2 = predesignCoolingWPerM2;
    }

    public double predesignHeatingWPerM2() {
        return predesignHeatingWPerM2;
    }

    public double predesignCoolingWPerM2() {
        return predesignCoolingWPerM2;
    }
}
