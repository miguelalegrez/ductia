package com.ductia.modules.equipment.domain;

public record SizingInput(
        double conditionedAreaM2,
        int bedroomCount,
        int bathroomCount,
        double totalHeatingDemandKw,
        double totalCoolingDemandKw,
        double radiantHeatingKw,
        double radiantCoolingKw,
        double coolingDeficitKw,
        double totalCircuitFlowLMin,
        double maxCircuitPressureDropKpa,
        double summerSupplyWaterC,
        double dewPointC
) {}
