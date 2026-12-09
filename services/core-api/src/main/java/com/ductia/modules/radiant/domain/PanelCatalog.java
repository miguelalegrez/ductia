package com.ductia.modules.radiant.domain;

import java.util.Map;

public final class PanelCatalog {

    private static final Map<PanelType, PanelSpec> SPECS = Map.of(
            PanelType.GYPSUM_2000, new PanelSpec(
                    PanelType.GYPSUM_2000, 2.0, 1.2,
                    3.511, 1.073, 5.114, 1.063,
                    246.29504, 1.1785,
                    "DUCTIA_PANEL_2000", "EN 14037 (23.58.KTO.008) / EN 14240 (23.58.KTO.007)"
            ),
            PanelType.GYPSUM_1000, new PanelSpec(
                    PanelType.GYPSUM_1000, 1.0, 1.2,
                    3.511, 1.073, 5.114, 1.063,
                    246.29504, 1.1785,
                    "DUCTIA_PANEL_1000", "EN 14037 (23.58.KTO.008) / EN 14240 (23.58.KTO.007)"
            ),
            PanelType.GYPSUM_500, new PanelSpec(
                    PanelType.GYPSUM_500, 0.5, 1.2,
                    3.511, 1.073, 5.114, 1.063,
                    108.68854, 1.2748,
                    "DUCTIA_PANEL_500", "EN 14037 (23.58.KTO.008) / Δp 23.58.KTO.011"
            ),
            PanelType.ALU_600, new PanelSpec(
                    PanelType.ALU_600, 0.6, 0.6,
                    3.374, 1.077, 4.057, 1.080,
                    24.316, 1.475,
                    "DUCTIA_PANEL_600", "EN 14037-5:2016 / EN 14240:2004 / Δp 19.58.EMP.003"
            )
    );

    private PanelCatalog() {}

    public static PanelSpec of(PanelType type) {
        return SPECS.get(type);
    }
}
