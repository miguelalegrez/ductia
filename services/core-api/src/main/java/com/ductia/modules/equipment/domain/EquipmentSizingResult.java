package com.ductia.modules.equipment.domain;

import java.util.List;

public record EquipmentSizingResult(
        int detectedBedrooms,
        double estimatedOccupants,
        int dhwDailyDemandLiters60C,
        double coolingDeficitKw,
        double totalHydraulicFlowM3h,
        double requiredPumpHeadM,
        int catalogSize,
        int llmTokensUsed,
        List<EquipmentRecommendation> recommendations
) {}
