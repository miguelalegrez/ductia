package com.ductia.modules.equipment.domain;

public enum EquipmentCategory {
    DEHUMIDIFIER("Deshumidificación radiante"),
    DHW_HEAT_PUMP("Agua caliente sanitaria (ACS)"),
    AIR_CONDITIONING_DUCT("Aire acondicionado por conductos"),
    AIR_CONDITIONING_SPLIT("Aire acondicionado split 1×1"),
    BUFFER_TANK("Depósito de inercia"),
    PUMP_GROUP("Grupo hidráulico y mezcla"),
    PIPE_INSULATION("Aislamiento de tuberías");

    private final String labelEs;

    EquipmentCategory(String labelEs) {
        this.labelEs = labelEs;
    }

    public String labelEs() {
        return labelEs;
    }
}
