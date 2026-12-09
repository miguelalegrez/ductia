package com.ductia.modules.radiant.domain;

// NOTE(learning-es): Dominio 100 % Java 21 puro (cero imports de Spring/Jackson/JPA).
// Catálogo de paneles radiantes RKS con dimensiones reales de obra.
public enum PanelType {
    GYPSUM_2000("2000x1200"),
    GYPSUM_1000("1000x1200"),
    GYPSUM_500("500x1200"),
    ALU_600("600x600");

    private final String code;

    PanelType(String code) {
        this.code = code;
    }

    public String code() {
        return code;
    }
}
