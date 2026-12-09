package com.ductia.modules.equipment.domain;

import java.util.List;

// NOTE(learning-es): Ficha técnica inmutable de un equipo real del catálogo `CONTEXT/`.
// Cero dependencias de Spring/Jackson: el dominio es 100 % Java puro.
public record EquipmentSpec(
        String id,
        EquipmentCategory category,
        String manufacturer,
        String series,
        String model,
        String code,
        double coolingKw,
        double heatingKw,
        double dehumidificationL24h,
        int tankVolumeL,
        int airflowM3h,
        int waterFlowLh,
        double pressureDropKpa,
        double maxHeadM,
        String refrigerant,
        String dimensionsMm,
        String connectionSize,
        String noiseDbA,
        String datasheetRef,
        List<String> highlights
) {}
