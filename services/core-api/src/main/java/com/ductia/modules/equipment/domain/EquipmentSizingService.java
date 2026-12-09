package com.ductia.modules.equipment.domain;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

// NOTE(learning-es): Motor determinista de selección de equipos (0 tokens LLM).
// Dimensiona deshumidificación HiDew, ACS Domusa/Climer (CTE DB-HE 4), AA Ferroli Giada C/S,
// inercia Ferco, grupos IMP PUMPS NMT NEO y aislamiento K-FLEX ST PLUS a partir de los resultados del plano.
public final class EquipmentSizingService {

    private EquipmentSizingService() {}

    public static EquipmentSizingResult recommend(SizingInput input) {
        double area = Math.max(0.0, input.conditionedAreaM2());
        int bedrooms = Math.max(0, input.bedroomCount());
        double occupants = estimateCteOccupants(bedrooms, area);
        int dailyDhwLiters = (int) Math.round(occupants * 28.0);
        double deficitKw = Math.max(0.0, input.coolingDeficitKw());
        double totalFlowM3h = round2(Math.max(0.0, input.totalCircuitFlowLMin()) * 60.0 / 1000.0);
        double requiredHeadM = round2(Math.max(4.0, (Math.max(0.0, input.maxCircuitPressureDropKpa()) + 20.0) / 9.81));

        List<EquipmentRecommendation> recs = new ArrayList<>();
        recs.add(selectDehumidifier(input, area, deficitKw));
        recs.add(selectDhwHeatPump(bedrooms, occupants, dailyDhwLiters));
        recs.add(selectAirConditioningDuct(input));
        recs.add(selectAirConditioningSplitSupport(input, deficitKw));
        recs.add(selectBufferTank(input));
        recs.add(selectPumpGroup(totalFlowM3h, requiredHeadM));
        recs.add(selectPipeInsulation());

        return new EquipmentSizingResult(
                bedrooms,
                occupants,
                dailyDhwLiters,
                round2(deficitKw),
                totalFlowM3h,
                requiredHeadM,
                EquipmentCatalog.all().size(),
                0,
                List.copyOf(recs)
        );
    }

    private static EquipmentRecommendation selectDehumidifier(SizingInput input, double area, double deficitKw) {
        int units = Math.max(1, (int) Math.ceil(area / 140.0));
        double targetCoolingPerUnit = deficitKw / units;
        double targetLatentL24h = (area / units) * 0.16;

        List<EquipmentSpec> ceilingIntegrated = List.of(
                EquipmentCatalog.byId("hidew-ro-20-i"),
                EquipmentCatalog.byId("hidew-ro-25-i"),
                EquipmentCatalog.byId("hidew-ro-30-i"),
                EquipmentCatalog.byId("hidew-ro-35-i")
        );

        EquipmentSpec primary = ceilingIntegrated.stream()
                .filter(s -> s.coolingKw() >= targetCoolingPerUnit && s.dehumidificationL24h() >= targetLatentL24h)
                .findFirst()
                .orElse(ceilingIntegrated.getLast());

        EquipmentSpec alternative = primary.id().equals("hidew-ro-35-i") || primary.id().equals("hidew-ro-30-i")
                ? EquipmentCatalog.byId("hidew-rv-35-i")
                : EquipmentCatalog.byId("hidew-rv-25-i");

        if (deficitKw < 0.3) {
            alternative = EquipmentCatalog.byId("hidew-ro-25-a");
        }

        double addedCoolingKw = round2(primary.coolingKw() * units);
        double residualDeficitKw = round2(Math.max(0.0, deficitKw - addedCoolingKw));
        double dewMargin = round2(input.summerSupplyWaterC() - input.dewPointC());

        String status = "ok";
        List<String> notes = new ArrayList<>();
        notes.add(String.format(
                "%d ud. × %s aporta %.2f kW de frío sensible/latente y %.0f l/24h (caudal agua %d l/h, Δp %.0f kPa por unidad).",
                units, primary.model(), addedCoolingKw, primary.dehumidificationL24h() * units,
                primary.waterFlowLh(), primary.pressureDropKpa()
        ));
        if (residualDeficitKw > 0.25) {
            status = "warning";
            notes.add(String.format(
                    "Queda un déficit de frío residual de %.2f kW en punta de verano: valorar 1 unidad adicional o apoyo con Ferroli GIADA.",
                    residualDeficitKw
            ));
        }
        if (dewMargin < 1.5) {
            status = "warning";
            notes.add(String.format(
                    "Margen de rocío ajustado (%.2f K con agua a %.1f °C): activar gestión de punto de rocío y alarma Modbus del equipo HiDew.",
                    dewMargin, input.summerSupplyWaterC()
            ));
        }
        notes.add("Trampilla registrable obligatoria en falso techo (altura equipo 250 mm, boquillas Ø160/180).");

        String basis = String.format(
                "Superficie %.1f m² · déficit frío techo %.2f kW · punto de rocío %.2f °C (%d unidad/es por planta/zona).",
                area, deficitKw, input.dewPointC(), units
        );

        return new EquipmentRecommendation(
                EquipmentCategory.DEHUMIDIFIER,
                EquipmentCategory.DEHUMIDIFIER.labelEs(),
                "Deshumidificador integrado con apoyo de frío para techo radiante",
                units,
                primary,
                alternative,
                basis,
                "RITE IT 1.1.4.1.2 (control de condensaciones HR ≤ 53 % a 23 °C)",
                status,
                List.copyOf(notes)
        );
    }

    private static EquipmentRecommendation selectDhwHeatPump(int bedrooms, double occupants, int dailyLiters60C) {
        int requiredTankL = (int) Math.ceil(dailyLiters60C * 1.25);

        EquipmentSpec primary;
        EquipmentSpec alternative;
        int quantity = 1;
        String status = "ok";

        if (requiredTankL <= 150) {
            primary = EquipmentCatalog.byId("domusa-hydrea-150");
            alternative = EquipmentCatalog.byId("climer-eh160");
        } else if (requiredTankL <= 200) {
            primary = EquipmentCatalog.byId("domusa-hydrea-200");
            alternative = EquipmentCatalog.byId("climer-eh200");
        } else if (requiredTankL <= 280) {
            primary = EquipmentCatalog.byId("domusa-hydrea-280");
            alternative = EquipmentCatalog.byId("climer-eh260");
        } else {
            quantity = (int) Math.ceil(requiredTankL / 280.0);
            primary = EquipmentCatalog.byId("domusa-hydrea-280");
            alternative = EquipmentCatalog.byId("climer-eh260");
            status = "warning";
        }

        List<String> notes = new ArrayList<>();
        notes.add(String.format(
                "Demanda CTE DB-HE 4: %.1f personas × 28 l/día = %d l/día a 60 °C (volumen recomendado ≥ %d L).",
                occupants, dailyLiters60C, requiredTankL
        ));
        notes.add("Domusa HYDREA priorizada por refrigerante natural R290 (GWP = 3) y cuba de acero inoxidable dúplex 2205.");
        notes.add("Si aspira/expulsa en el mismo local técnico, verificar volumen ≥ 20 m³ o canalizar conductos lisos aislados (Ø160 máx. 17 m).");
        if (primary.id().equals("domusa-hydrea-150")) {
            notes.add("Nota fabricante: prohibido instalar circuito de recirculación de ACS en HYDREA 150 (disponible desde 200 L).");
        }

        String basis = bedrooms > 0
                ? String.format("%d dormitorio(s) detectado(s) en el DXF → %.1f ocupantes (CTE DB-HE 4) → %d l/día.", bedrooms, occupants, dailyLiters60C)
                : String.format("Ocupación estimada por superficie → %.1f ocupantes (CTE DB-HE 4) → %d l/día.", occupants, dailyLiters60C);

        return new EquipmentRecommendation(
                EquipmentCategory.DHW_HEAT_PUMP,
                EquipmentCategory.DHW_HEAT_PUMP.labelEs(),
                "Bomba de calor aerotérmica monobloque para ACS",
                quantity,
                primary,
                alternative,
                basis,
                "CTE DB-HE 4 (Tabla 4.1 demanda ACS 28 l/día·persona a 60 °C)",
                status,
                List.copyOf(notes)
        );
    }

    private static EquipmentRecommendation selectAirConditioningDuct(SizingInput input) {
        double peakLoadKw = Math.max(input.totalCoolingDemandKw(), input.totalHeatingDemandKw());
        double designTargetKw = round2(peakLoadKw * 1.05);

        List<EquipmentSpec> ducts = EquipmentCatalog.byCategory(EquipmentCategory.AIR_CONDITIONING_DUCT)
                .stream()
                .sorted(Comparator.comparingDouble(EquipmentSpec::coolingKw))
                .toList();

        int units = designTargetKw > 14.5 ? (int) Math.ceil(designTargetKw / 10.0) : 1;
        double perUnitTargetKw = designTargetKw / units;

        EquipmentSpec primary = ducts.stream()
                .filter(s -> s.coolingKw() >= perUnitTargetKw)
                .findFirst()
                .orElse(ducts.getLast());

        int idx = ducts.indexOf(primary);
        EquipmentSpec alternative = idx + 1 < ducts.size() ? ducts.get(idx + 1) : ducts.get(Math.max(0, idx - 1));

        List<String> notes = List.of(
                String.format(
                        "Opción todo-aire o sistema zonificado Airzone (pasarela AZX8GTCGM4): %d × %s ofrece %.2f kW frío / %.2f kW calor.",
                        units, primary.model(), round2(primary.coolingKw() * units), round2(primary.heatingKw() * units)
                ),
                String.format(
                        "Altura unidad interior %s y presión estática disponible hasta 160 Pa (caudal %d m³/h por equipo).",
                        primary.dimensionsMm(), primary.airflowM3h()
                ),
                "En modelos 12–30 añadir sifones frigoríficos cada 6 m de desnivel (cada 10 m en 36–55T)."
        );

        String basis = String.format(
                "Carga térmica global estimada: %.2f kW calor / %.2f kW frío (+5 %% margen = %.2f kW).",
                input.totalHeatingDemandKw(), input.totalCoolingDemandKw(), designTargetKw
        );

        return new EquipmentRecommendation(
                EquipmentCategory.AIR_CONDITIONING_DUCT,
                EquipmentCategory.AIR_CONDITIONING_DUCT.labelEs(),
                "Alternativa / climatización por conductos zonificada",
                units,
                primary,
                alternative,
                basis,
                "RITE IT 1.2.4.3.2 (zonificación por estancias) + Reg. UE 2024/573 (R32)",
                "ok",
                notes
        );
    }

    private static EquipmentRecommendation selectAirConditioningSplitSupport(SizingInput input, double deficitKw) {
        double targetKw = deficitKw > 0.5 ? deficitKw : Math.max(2.5, input.totalCoolingDemandKw() * 0.35);

        List<EquipmentSpec> splits = EquipmentCatalog.byCategory(EquipmentCategory.AIR_CONDITIONING_SPLIT)
                .stream()
                .sorted(Comparator.comparingDouble(EquipmentSpec::coolingKw))
                .toList();

        int units = targetKw > 6.8 ? (int) Math.ceil(targetKw / 5.0) : 1;
        double perUnitTargetKw = targetKw / units;

        EquipmentSpec primary = splits.stream()
                .filter(s -> s.coolingKw() >= perUnitTargetKw)
                .findFirst()
                .orElse(splits.getLast());

        int idx = splits.indexOf(primary);
        EquipmentSpec alternative = idx + 1 < splits.size() ? splits.get(idx + 1) : splits.get(Math.max(0, idx - 1));

        String basis = deficitKw > 0.5
                ? String.format("Apoyo puntual para cubrir el déficit de frío sensible de %.2f kW en estancias críticas.", deficitKw)
                : String.format("Apoyo rápido de salón/zona de día (~%.2f kW) sin necesidad de conductos.", targetKw);

        List<String> notes = List.of(
                String.format("%d × %s: %.2f kW frío / %.2f kW calor, nivel sonoro %s.",
                        units, primary.model(), round2(primary.coolingKw() * units), round2(primary.heatingKw() * units), primary.noiseDbA()),
                "Ideal para picos de carga solar o estancias donde no interese instalar falso techo de conductos."
        );

        return new EquipmentRecommendation(
                EquipmentCategory.AIR_CONDITIONING_SPLIT,
                EquipmentCategory.AIR_CONDITIONING_SPLIT.labelEs(),
                "Apoyo puntual por split 1×1 (sin conductos)",
                units,
                primary,
                alternative,
                basis,
                "EN 14511 / EN 14825 (SEER A++ / SCOP A+++)",
                "ok",
                notes
        );
    }

    private static EquipmentRecommendation selectBufferTank(SizingInput input) {
        double peakKw = Math.max(input.totalHeatingDemandKw(), input.totalCoolingDemandKw());
        double requiredLiters = Math.max(50.0, peakKw * 8.0);

        EquipmentSpec primary;
        EquipmentSpec alternative;
        int quantity = 1;

        if (requiredLiters <= 55.0) {
            primary = EquipmentCatalog.byId("ferco-ina50h");
            alternative = EquipmentCatalog.byId("ferco-ina100h");
        } else if (requiredLiters <= 115.0) {
            primary = EquipmentCatalog.byId("ferco-ina100h");
            alternative = EquipmentCatalog.byId("ferco-ina100v");
        } else {
            quantity = (int) Math.ceil(requiredLiters / 100.0);
            primary = EquipmentCatalog.byId("ferco-ina100v");
            alternative = EquipmentCatalog.byId("ferco-ina100h");
        }

        String basis = String.format(
                "Potencia térmica pico %.2f kW × 8 l/kW ≈ %.0f L mínimos de inercia para evitar ciclos cortos y desescarches.",
                peakKw, requiredLiters
        );

        List<String> notes = List.of(
                String.format("%d × %s (%d L totales, aislamiento PU rígido 50 mm apto para servicio calor/frío).",
                        quantity, primary.model(), primary.tankVolumeL() * quantity),
                "Conexiones hidráulicas 1 1/4\" H con tomas dedicadas para purga 1/2\" y vaina de sonda."
        );

        return new EquipmentRecommendation(
                EquipmentCategory.BUFFER_TANK,
                EquipmentCategory.BUFFER_TANK.labelEs(),
                "Depósito de inercia hidráulica para aerotermia",
                quantity,
                primary,
                alternative,
                basis,
                "RITE IT 1.3.4.2.4 (estabilidad térmica y desescarche en bombas de calor)",
                "ok",
                notes
        );
    }

    private static EquipmentRecommendation selectPumpGroup(double totalFlowM3h, double requiredHeadM) {
        EquipmentSpec primary;
        EquipmentSpec alternative = EquipmentCatalog.byId("imp-nmt-neo-25-80-dir");
        String status = "ok";

        if (totalFlowM3h > 3.2) {
            primary = EquipmentCatalog.byId("imp-nmt-neo-32-100-3w");
        } else if (requiredHeadM > 7.5 || totalFlowM3h > 2.4) {
            primary = EquipmentCatalog.byId("imp-nmt-neo-25-100-3w");
        } else if (requiredHeadM > 5.5) {
            primary = EquipmentCatalog.byId("imp-nmt-neo-25-80-3w");
        } else {
            primary = EquipmentCatalog.byId("imp-nmt-neo-25-60-3w");
        }

        List<String> notes = new ArrayList<>();
        notes.add(String.format(
                "Caudal total de vías %.2f m³/h y altura manométrica estimada %.2f mca → grupo DN%s con bomba %s (hasta %.0f mca).",
                totalFlowM3h, requiredHeadM, primary.id().contains("-32-") ? "32" : "25", primary.model(), primary.maxHeadM()
        ));
        notes.add("Se selecciona versión con válvula mezcladora de 3 vías motorizada (3 puntos) para regular temperatura de impulsión y evitar condensación en verano.");
        if (requiredHeadM > primary.maxHeadM()) {
            status = "warning";
            notes.add("Pérdida de carga elevada en la vía más desfavorable: revisar equilibrado de circuitos o dividir en 2 colectores.");
        }

        String basis = String.format(
                "Suma de caudales de vías (%.2f m³/h) + vía crítica con margen de colector/tubería (%.2f mca).",
                totalFlowM3h, requiredHeadM
        );

        return new EquipmentRecommendation(
                EquipmentCategory.PUMP_GROUP,
                EquipmentCategory.PUMP_GROUP.labelEs(),
                "Grupo de bombeo y mezcla motorizada para techo radiante",
                1,
                primary,
                alternative,
                basis,
                "RITE IT 1.2.4.2.5 + IT 1.2.4.2.7 (circuladores alta eficiencia EEI ≤ 0,20)",
                status,
                List.copyOf(notes)
        );
    }

    private static EquipmentRecommendation selectPipeInsulation() {
        EquipmentSpec primary = EquipmentCatalog.byId("kflex-st-plus-25");
        return new EquipmentRecommendation(
                EquipmentCategory.PIPE_INSULATION,
                EquipmentCategory.PIPE_INSULATION.labelEs(),
                "Aislamiento elastomérico de tuberías de distribución y colectores",
                1,
                primary,
                null,
                "Tubería multicapa Ø20 (D ≤ 35 mm) en servicio alternativo calor (40 °C) / frío (13 °C) en falso techo interior.",
                "RITE IT 1.2.4.2.1 (Tablas 1.2.4.2.1 y 1.2.4.2.3) + EN 14304",
                "ok",
                List.of(
                        "Espesor mínimo exigido 25 mm en servicio calor/frío (la excepción de 10 mm no aplica en falso techo).",
                        "K-FLEX ST PLUS (λ40°C ≤ 0,037 W/m·K, µ = 10.000, BL-s2,d0) cumple holgadamente barrera de vapor y reacción al fuego.",
                        "Aplicar el mismo espesor en ida, retorno, accesorios y colectores."
                )
        );
    }

    public static double estimateCteOccupants(int bedrooms, double areaM2) {
        if (bedrooms <= 0) {
            return Math.max(2.0, Math.round(areaM2 / 35.0));
        }
        return switch (bedrooms) {
            case 1 -> 1.5;
            case 2 -> 3.0;
            case 3 -> 4.0;
            case 4 -> 5.0;
            case 5 -> 6.0;
            default -> bedrooms + 1.0;
        };
    }

    private static double round2(double value) {
        return Math.round(value * 100.0) / 100.0;
    }
}
