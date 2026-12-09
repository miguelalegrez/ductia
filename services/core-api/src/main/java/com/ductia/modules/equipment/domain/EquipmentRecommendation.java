package com.ductia.modules.equipment.domain;

import java.util.List;

public record EquipmentRecommendation(
        EquipmentCategory category,
        String categoryLabel,
        String roleTitle,
        int quantity,
        EquipmentSpec primary,
        EquipmentSpec alternative,
        String sizingBasis,
        String normativeRef,
        String status,
        List<String> notes
) {}
