package com.ductia.modules.equipment.domain;

import java.util.List;

// NOTE(learning-es): Catálogo certificado de equipos extraído fielmente de las fichas técnicas
// reales de `AUTOCAD TECHO/CONTEXT/` (HiDew, Ferroli, Domusa Teknik, Climer, Ferco, IMP PUMPS, K-FLEX).
public final class EquipmentCatalog {

    private static final List<EquipmentSpec> ALL = List.of(
            // =========================================================================
            // 1. DEHUMIDIFIERS FOR RADIANT SYSTEMS — HiDew RO (Ceiling) & RV (Wall)
            // Source: MIUM R_ - rev04.0 - HIDEW - ES.pdf (Table 3.1, p. 12 & p. 22-24)
            // =========================================================================
            new EquipmentSpec(
                    "hidew-ro-20-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RO-I (falso techo)", "RO 20 I",
                    "RO-20-I", 1.356, 0.750, 16.0, 0, 200, 150, 18.0, 0.0,
                    "R513A (GWP 631)", "710 × 520 × 250 mm", "Aire Ø160 · Agua 1/2\" H", "37 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Integración en frío (+1,36 kW)", "Control de punto de rocío y Modbus RS485", "Sifón incorporado en falso techo")
            ),
            new EquipmentSpec(
                    "hidew-ro-25-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RO-I (falso techo)", "RO 25 I",
                    "RO-25-I", 1.818, 0.910, 25.0, 0, 260, 175, 23.0, 0.0,
                    "R513A (GWP 631)", "710 × 520 × 250 mm", "Aire Ø160 · Agua 1/2\" H", "39 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Integración en frío (+1,82 kW)", "Control de punto de rocío y Modbus RS485", "Ventilador EC hasta 230 Pa modulante")
            ),
            new EquipmentSpec(
                    "hidew-ro-30-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RO-I (falso techo)", "RO 30 I",
                    "RO-30-I", 2.069, 1.030, 28.0, 0, 300, 200, 28.0, 0.0,
                    "R513A (GWP 631)", "710 × 520 × 250 mm", "Aire Ø180 · Agua 1/2\" H", "40 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Integración en frío (+2,07 kW)", "Control de punto de rocío y Modbus RS485", "Ventilador EC hasta 200 Pa modulante")
            ),
            new EquipmentSpec(
                    "hidew-ro-35-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RO-I (falso techo)", "RO 35 I",
                    "RO-35-I", 2.425, 1.150, 32.0, 0, 350, 220, 34.0, 0.0,
                    "R513A (GWP 631)", "710 × 520 × 250 mm", "Aire Ø180 · Agua 1/2\" H", "42 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Integración en frío (+2,43 kW)", "Control de punto de rocío y Modbus RS485", "Caudal máximo 350 m³/h en 250 mm de altura")
            ),
            new EquipmentSpec(
                    "hidew-rv-25-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RV-I (mural empotrado)", "RV 25 I",
                    "RV-25-I", 1.818, 0.910, 25.0, 0, 260, 175, 23.0, 0.0,
                    "R513A (GWP 631)", "640 × 230 × 660 mm", "Rejilla frontal · Agua 1/2\" H", "37 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Alternativa mural cuando no hay falso techo", "Integración en frío (+1,82 kW)", "Empotrado, semiempotrado o pared vista")
            ),
            new EquipmentSpec(
                    "hidew-rv-35-i", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RV-I (mural empotrado)", "RV 35 I",
                    "RV-35-I", 2.425, 1.150, 30.0, 0, 350, 220, 34.0, 0.0,
                    "R513A (GWP 631)", "640 × 230 × 660 mm", "Rejilla frontal · Agua 1/2\" H", "40 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Alternativa mural de alta capacidad", "Integración en frío (+2,43 kW)", "Control Modbus RS485 y alarma punto de rocío")
            ),
            new EquipmentSpec(
                    "hidew-ro-25-a", EquipmentCategory.DEHUMIDIFIER, "HiDew", "RO-A (isotérmico)", "RO 25 A",
                    "RO-25-A", 0.0, 0.910, 25.0, 0, 260, 175, 20.0, 0.0,
                    "R513A (GWP 631)", "710 × 520 × 250 mm", "Aire Ø160 · Agua 1/2\" H", "39 dB(A)",
                    "HiDew RO-RV Rev.04 (Tabla 3.1)",
                    List.of("Deshumidificación isotérmica con aire neutro", "Ideal si el techo radiante cubre toda la carga sensible", "Puede operar en entretiempo sin agua fría (12 l/24h)")
            ),

            // =========================================================================
            // 2. DHW HEAT PUMPS (ACS) — Domusa Teknik HYDREA (R290) & Climer ECOHEAT
            // Sources: CDOC004191.pdf (p. 44-45) & Climer EH160 -200 y 260.pdf (p. 7-8)
            // =========================================================================
            new EquipmentSpec(
                    "domusa-hydrea-150", EquipmentCategory.DHW_HEAT_PUMP, "Domusa Teknik", "HYDREA (R290)", "HYDREA 150",
                    "HYDREA-150", 0.0, 1.0, 0.0, 150, 270, 0, 0.0, 0.0,
                    "R290 (GWP 3)", "Ø560 × 1475 mm", "Aire Ø120 · Agua G 1/2\"", "45 dB(A)",
                    "Domusa HYDREA CDOC004191 (p. 44)",
                    List.of("Refrigerante natural R290 (GWP = 3)", "Cuba acero inoxidable dúplex 2205 (5 años garantía)", "Instalación mural · apoyo eléctrico 1,5 kW + FV")
            ),
            new EquipmentSpec(
                    "domusa-hydrea-200", EquipmentCategory.DHW_HEAT_PUMP, "Domusa Teknik", "HYDREA (R290)", "HYDREA 200",
                    "HYDREA-200", 0.0, 1.5, 0.0, 200, 290, 0, 0.0, 0.0,
                    "R290 (GWP 3)", "Ø560 × 1745 mm", "Aire Ø160/180 · Agua G 3/4\"", "49 dB(A)",
                    "Domusa HYDREA CDOC004191 (p. 44)",
                    List.of("Refrigerante natural R290 (GWP = 3)", "Hasta 65 °C solo con bomba de calor · antilegionela", "Admite recirculación de ACS y contacto fotovoltaica")
            ),
            new EquipmentSpec(
                    "domusa-hydrea-280", EquipmentCategory.DHW_HEAT_PUMP, "Domusa Teknik", "HYDREA (R290)", "HYDREA 280",
                    "HYDREA-280", 0.0, 1.5, 0.0, 280, 290, 0, 0.0, 0.0,
                    "R290 (GWP 3)", "Ø600 × 1990 mm", "Aire Ø160/180 · Agua G 3/4\"", "49 dB(A)",
                    "Domusa HYDREA CDOC004191 (p. 44)",
                    List.of("Refrigerante natural R290 (GWP = 3)", "280 L para viviendas de 4–6 dormitorios (disponible 280 S solar)", "Cuba inox dúplex 2205 · conducto máx. 17 m (Ø160)")
            ),
            new EquipmentSpec(
                    "climer-eh160", EquipmentCategory.DHW_HEAT_PUMP, "Climer", "ECOHEAT", "ECOHEAT EH160",
                    "EH160", 0.0, 1.84, 0.0, 160, 350, 0, 0.0, 0.0,
                    "R134a (950 g)", "585 × 587 × 1297 mm", "Aire Ø160 · Agua 3/4\"", "N/D",
                    "Climer ECOHEAT V2REV1ES0622 (p. 8)",
                    List.of("Perfil L · SCOP 2,8 (14 °C) · Clase A", "Tomas aire Ø160 hasta 17 m / 70 Pa", "Contacto fotovoltaica + antilegionela 65 °C")
            ),
            new EquipmentSpec(
                    "climer-eh200", EquipmentCategory.DHW_HEAT_PUMP, "Climer", "ECOHEAT", "ECOHEAT EH200",
                    "EH200", 0.0, 1.84, 0.0, 200, 350, 0, 0.0, 0.0,
                    "R134a (950 g)", "585 × 587 × 1527 mm", "Aire Ø160 · Agua 3/4\"", "N/D",
                    "Climer ECOHEAT V2REV1ES0622 (p. 8)",
                    List.of("Perfil L · SCOP 3,1 (14 °C) · Clase A", "Recirculación 3/4\" y resistencia apoyo 1,5 kW", "Carcasa desmontable frontal y lateral")
            ),
            new EquipmentSpec(
                    "climer-eh260", EquipmentCategory.DHW_HEAT_PUMP, "Climer", "ECOHEAT", "ECOHEAT EH260",
                    "EH260", 0.0, 1.84, 0.0, 260, 350, 0, 0.0, 0.0,
                    "R134a (950 g)", "585 × 587 × 1945 mm", "Aire Ø160 · Agua 3/4\"", "N/D",
                    "Climer ECOHEAT V2REV1ES0622 (p. 8)",
                    List.of("Perfil XL · SCOP 3,0 (14 °C) · Clase A", "260 L con bomba de calor hasta 55 °C / resistencia 70 °C", "Contacto fotovoltaica + antilegionela 65 °C")
            ),

            // =========================================================================
            // 3. AIR CONDITIONING DUCTED — Ferroli GIADA C CONDUCTOS (12 to 55T)
            // Source: ficha-tecnica-giada-c-conductos.pdf (p. 2-6)
            // =========================================================================
            new EquipmentSpec(
                    "ferroli-giada-c-12", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 12",
                    "4B4970129", 3.52, 3.37, 0.0, 0, 660, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 200 × 700 × 450 mm", "Frig. 1/4\" - 3/8\" · máx. 25 m", "26–35 dB(A)",
                    "Ferroli GIADA C Conductos (p. 2-4)",
                    List.of("SEER 6,5 (A++) · SCOP cálido 5,1 (A+++)", "Altura ultra-compacta 200 mm · hasta 100 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-18", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 18",
                    "4B4970189", 5.28, 6.01, 0.0, 0, 900, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 700 × 750 mm", "Frig. 1/4\" - 1/2\" · máx. 30 m", "25–36,5 dB(A)",
                    "Ferroli GIADA C Conductos (p. 2-4)",
                    List.of("SEER 6,5 (A++) · SCOP cálido 5,1 (A+++)", "Altura 245 mm · presión estática hasta 160 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-24", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 24",
                    "4B4970249", 7.03, 8.00, 0.0, 0, 1200, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 1000 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 50 m", "27,5–33,5 dB(A)",
                    "Ferroli GIADA C Conductos (p. 2-4)",
                    List.of("SEER 6,6 (A++) · SCOP cálido 5,4 (A+++)", "Altura 245 mm · presión estática hasta 160 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-30", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 30",
                    "4B4970309", 8.62, 9.38, 0.0, 0, 1500, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 1000 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 50 m", "30–39 dB(A)",
                    "Ferroli GIADA C Conductos (p. 2-4)",
                    List.of("SEER 6,6 (A++) · SCOP cálido 5,5 (A+++)", "Caudal 1.500 m³/h · presión estática hasta 160 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-36", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 36",
                    "4B4970369", 9.80, 10.30, 0.0, 0, 1700, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 1200 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 75 m", "29–38 dB(A)",
                    "Ferroli GIADA C Conductos (p. 3-5)",
                    List.of("SEER 6,3 (A++) · SCOP cálido 5,1 (A+++)", "Monofásico 230 V · presión estática hasta 160 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-42", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 42",
                    "4B4970429", 10.64, 13.48, 0.0, 0, 2000, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 1200 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 75 m", "33–39 dB(A)",
                    "Ferroli GIADA C Conductos (p. 3-5)",
                    List.of("SEER 6,1 (A++) · SCOP cálido 5,1 (A+++)", "Caudal 2.000 m³/h · presión estática hasta 160 Pa", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-48", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 48",
                    "4B4970489", 12.40, 15.12, 0.0, 0, 2000, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 245 × 1200 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 75 m", "36–46 dB(A)",
                    "Ferroli GIADA C Conductos (p. 3-5)",
                    List.of("SEER 6,1 (A++) · Monofásico 230 V", "Caudal 2.000 m³/h · longitud línea hasta 75 m", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),
            new EquipmentSpec(
                    "ferroli-giada-c-55t", EquipmentCategory.AIR_CONDITIONING_DUCT, "Ferroli", "GIADA C Conductos", "GIADA C 55T",
                    "4B4970559", 15.24, 17.58, 0.0, 0, 2200, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 300 × 1200 × 750 mm", "Frig. 3/8\" - 5/8\" · máx. 75 m", "38–44,5 dB(A)",
                    "Ferroli GIADA C Conductos (p. 3-5)",
                    List.of("Trifásico 400 V (UE) · SEER 6,1 (A++)", "Caudal 2.200 m³/h · altura UI 300 mm", "Compatible Airzone (pasarela AZX8GTCGM4)")
            ),

            // =========================================================================
            // 4. AIR CONDITIONING SPLIT 1x1 — Ferroli GIADA S (9 to 24)
            // Source: ficha-tecnica-giada-s.pdf (p. 2-4)
            // =========================================================================
            new EquipmentSpec(
                    "ferroli-giada-s-9", EquipmentCategory.AIR_CONDITIONING_SPLIT, "Ferroli", "GIADA S Split 1×1", "GIADA S 9",
                    "4B3970099", 2.77, 2.93, 0.0, 0, 466, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 285 × 805 × 194 mm", "Frig. 1/4\" - 3/8\" · máx. 25 m", "21–38,5 dB(A)",
                    "Ferroli GIADA S (p. 2-4)",
                    List.of("SEER 6,3 (A++) · SCOP cálido 5,1 (A+++)", "Split pared silencioso (21 dB en modo slow)", "WiFi + Bio HEPA + ionizador de serie")
            ),
            new EquipmentSpec(
                    "ferroli-giada-s-12", EquipmentCategory.AIR_CONDITIONING_SPLIT, "Ferroli", "GIADA S Split 1×1", "GIADA S 12",
                    "4B3970129", 3.50, 3.57, 0.0, 0, 540, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 285 × 805 × 194 mm", "Frig. 1/4\" - 3/8\" · máx. 25 m", "22–40,5 dB(A)",
                    "Ferroli GIADA S (p. 2-4)",
                    List.of("SEER 6,1 (A++) · SCOP cálido 5,1 (A+++)", "3,50 kW frío nominal · ideal apoyo en salón", "WiFi + Bio HEPA + ionizador de serie")
            ),
            new EquipmentSpec(
                    "ferroli-giada-s-18", EquipmentCategory.AIR_CONDITIONING_SPLIT, "Ferroli", "GIADA S Split 1×1", "GIADA S 18",
                    "4B3970189", 5.27, 4.97, 0.0, 0, 840, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 302 × 957 × 213 mm", "Frig. 1/4\" - 1/2\" · máx. 30 m", "25–42,5 dB(A)",
                    "Ferroli GIADA S (p. 2-4)",
                    List.of("SEER 7,4 (A++) · SCOP cálido 5,1 (A+++)", "5,27 kW frío nominal · alta eficiencia estacional", "WiFi + Bio HEPA + ionizador de serie")
            ),
            new EquipmentSpec(
                    "ferroli-giada-s-24", EquipmentCategory.AIR_CONDITIONING_SPLIT, "Ferroli", "GIADA S Split 1×1", "GIADA S 24",
                    "4B3970249", 6.90, 6.00, 0.0, 0, 980, 0, 0.0, 0.0,
                    "R32 (GWP 675)", "UI 327 × 1040 × 220 mm", "Frig. 3/8\" - 5/8\" · máx. 50 m", "28–45 dB(A)",
                    "Ferroli GIADA S (p. 2-4)",
                    List.of("SEER 6,1 (A++) · SCOP cálido 5,1 (A+++)", "6,90 kW frío nominal para grandes estancias", "WiFi + Bio HEPA + ionizador de serie")
            ),

            // =========================================================================
            // 5. BUFFER TANKS — Ferco INA50H / INA100H / INA100V
            // Source: Ficha-tecnica-Deposito-de-inercia-FERCO-INA100H.pdf
            // =========================================================================
            new EquipmentSpec(
                    "ferco-ina50h", EquipmentCategory.BUFFER_TANK, "Ferco", "INA Multiposición", "INA50H (50 L)",
                    "INA50H", 0.0, 0.0, 0.0, 50, 0, 0, 0.0, 0.0,
                    "Agua / glicol (-10 a 100 °C)", "Ø560 × 436 mm", "4 tomas 1 1/4\" H · purga 1/2\"", "0 dB(A)",
                    "Ferco INA50/100 (p. 1)",
                    List.of("Acero al carbono ST372 · 6 bar máx.", "Aislamiento poliuretano rígido 50 mm (42 kg/m³)", "Montaje mural vertical o suelo horizontal")
            ),
            new EquipmentSpec(
                    "ferco-ina100h", EquipmentCategory.BUFFER_TANK, "Ferco", "INA Multiposición", "INA100H (100 L)",
                    "INA100H", 0.0, 0.0, 0.0, 100, 0, 0, 0.0, 0.0,
                    "Agua / glicol (-10 a 100 °C)", "Ø560 × 736 mm", "4 tomas 1 1/4\" H · purga 1/2\"", "0 dB(A)",
                    "Ferco INA50/100 (p. 1)",
                    List.of("100 L · acero ST372 · 6 bar máx.", "Aislamiento PU 50 mm · válido para calor y frío", "Montaje mural vertical o suelo horizontal")
            ),
            new EquipmentSpec(
                    "ferco-ina100v", EquipmentCategory.BUFFER_TANK, "Ferco", "INA Vertical", "INA100V (100 L suelo)",
                    "INA100", 0.0, 0.0, 0.0, 100, 0, 0, 0.0, 0.0,
                    "Agua / glicol (-10 a 100 °C)", "Ø560 × 755 mm", "4 tomas 1 1/4\" H · vaciado 1/2\"", "0 dB(A)",
                    "Ferco INA50/100 (p. 2)",
                    List.of("100 L vertical sobre suelo · 31 kg vacío", "Toma resistencia 1 1/4\" y 2 vainas de sonda 1/2\"", "Aislamiento poliuretano rígido 50 mm")
            ),

            // =========================================================================
            // 6. HYDRONIC PUMP & 3-WAY MIXING GROUPS — IMP PUMPS NMT NEO
            // Source: Katalog_Grupe_NMT_NEO_februar_2024_mail-1.pdf (p. 2-4)
            // =========================================================================
            new EquipmentSpec(
                    "imp-nmt-neo-25-60-3w", EquipmentCategory.PUMP_GROUP, "IMP PUMPS", "Grupo mezcla 3 vías", "NMT NEO 25/60-180 (3 vías)",
                    "979528901", 0.0, 0.0, 0.0, 0, 0, 2200, 0.0, 6.0,
                    "Agua / glicol (máx. 110 °C)", "DN25 · entre ejes 125 mm", "G 1 1/2\" M - G 1\" F", "Silencioso",
                    "IMP PUMPS NMT NEO 2024 (p. 3-4)",
                    List.of("Válvula mezcladora 3 vías motorizada 3 puntos (10 N·m)", "Bomba alta eficiencia EEI 0,17 · máx. 35 W · 6 mca", "Carcasa aislante EPP incluida · 10 bar")
            ),
            new EquipmentSpec(
                    "imp-nmt-neo-25-80-3w", EquipmentCategory.PUMP_GROUP, "IMP PUMPS", "Grupo mezcla 3 vías", "NMT NEO 25/80-180 (3 vías)",
                    "979528903", 0.0, 0.0, 0.0, 0, 0, 2800, 0.0, 8.0,
                    "Agua / glicol (máx. 110 °C)", "DN25 · entre ejes 125 mm", "G 1 1/2\" M - G 1\" F", "Silencioso",
                    "IMP PUMPS NMT NEO 2024 (p. 3-4)",
                    List.of("Válvula mezcladora 3 vías motorizada para control de rocío", "Bomba alta eficiencia EEI 0,18 · máx. 50 W · 8 mca", "Carcasa aislante EPP incluida · 10 bar")
            ),
            new EquipmentSpec(
                    "imp-nmt-neo-25-100-3w", EquipmentCategory.PUMP_GROUP, "IMP PUMPS", "Grupo mezcla 3 vías", "NMT NEO 25/100-180 (3 vías)",
                    "979528904", 0.0, 0.0, 0.0, 0, 0, 3500, 0.0, 10.0,
                    "Agua / glicol (máx. 110 °C)", "DN25 · entre ejes 125 mm", "G 1 1/2\" M - G 1\" F", "Silencioso",
                    "IMP PUMPS NMT NEO 2024 (p. 3-4)",
                    List.of("Válvula mezcladora 3 vías motorizada (10 N·m)", "Bomba alta eficiencia EEI 0,18 · máx. 90 W · 10 mca", "3 curvas de presión constante ideales para techo radiante")
            ),
            new EquipmentSpec(
                    "imp-nmt-neo-32-100-3w", EquipmentCategory.PUMP_GROUP, "IMP PUMPS", "Grupo mezcla 3 vías", "NMT NEO 32/100-180 (3 vías)",
                    "979528916", 0.0, 0.0, 0.0, 0, 0, 4800, 0.0, 10.0,
                    "Agua / glicol (máx. 110 °C)", "DN32 · entre ejes 125 mm", "G 2\" M - G 1 1/4\" F", "Silencioso",
                    "IMP PUMPS NMT NEO 2024 (p. 3-4)",
                    List.of("Caudal elevado DN32 para grandes colectores", "Válvula mezcladora 3 vías motorizada · EEI 0,18 · 10 mca", "Carcasa aislante EPP incluida · 10 bar")
            ),
            new EquipmentSpec(
                    "imp-nmt-neo-25-80-dir", EquipmentCategory.PUMP_GROUP, "IMP PUMPS", "Grupo directo", "NMT NEO 25/80-180 (Directo)",
                    "979528895", 0.0, 0.0, 0.0, 0, 0, 2800, 0.0, 8.0,
                    "Agua / glicol (máx. 110 °C)", "DN25 · entre ejes 125 mm", "G 1 1/2\" M - G 1\" F", "Silencioso",
                    "IMP PUMPS NMT NEO 2024 (p. 2-4)",
                    List.of("Alternativa directa cuando la aerotermia modula impulsión por curva climática", "Bomba EEI 0,18 · 8 mca · 50 W máx.", "Carcasa aislante EPP incluida · 10 bar")
            ),

            // =========================================================================
            // 7. PIPE INSULATION — K-FLEX ST PLUS (EN 14304)
            // Source: ENG_DOP K-FLEX ST PLUS - 6-25mm thk pipe 02010106201-0013.pdf
            // =========================================================================
            new EquipmentSpec(
                    "kflex-st-plus-25", EquipmentCategory.PIPE_INSULATION, "K-FLEX", "ST PLUS (EN 14304)", "ST PLUS 25 mm",
                    "02010106201-0013", 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0,
                    "Espuma elastomérica (-40 a +110 °C)", "Espesor 25 mm · Ø interior 6–300 mm", "Tubería Ø20 / colectores", "N/A",
                    "DoP 02010106201-0013-CPR-16",
                    List.of("λ0°C ≤ 0,033 · λ40°C ≤ 0,037 W/(m·K) (mejora λ 0,040 RITE)", "Barrera de vapor integrada µ = 10.000 (anticondensación)", "Reacción al fuego BL-s2,d0 · cumple RITE IT 1.2.4.2.1")
            )
    );

    private EquipmentCatalog() {}

    public static List<EquipmentSpec> all() {
        return ALL;
    }

    public static List<EquipmentSpec> byCategory(EquipmentCategory category) {
        return ALL.stream().filter(spec -> spec.category() == category).toList();
    }

    public static EquipmentSpec byId(String id) {
        return ALL.stream()
                .filter(spec -> spec.id().equals(id))
                .findFirst()
                .orElseThrow(() -> new IllegalArgumentException("Unknown equipment spec id: " + id));
    }
}
