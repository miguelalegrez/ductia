package com.ductia.modules.equipment;

import static org.assertj.core.api.Assertions.assertThat;

import com.ductia.modules.equipment.domain.EquipmentCatalog;
import com.ductia.modules.equipment.domain.EquipmentCategory;
import com.ductia.modules.equipment.domain.EquipmentRecommendation;
import com.ductia.modules.equipment.domain.EquipmentSizingResult;
import com.ductia.modules.equipment.domain.EquipmentSizingService;
import com.ductia.modules.equipment.domain.SizingInput;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

class EquipmentSizingTest {

    @Test
    void equipmentDomainMustStayFrameworkFree() throws IOException {
        Path domainDir = Path.of("src/main/java/com/ductia/modules/equipment/domain");
        try (Stream<Path> files = Files.list(domainDir)) {
            List<Path> javaFiles = files.filter(p -> p.toString().endsWith(".java")).toList();
            assertThat(javaFiles).isNotEmpty();
            for (Path file : javaFiles) {
                String content = Files.readString(file);
                assertThat(content)
                        .as("Domain file %s must not import Spring, Jackson, JPA, or AI SDKs", file.getFileName())
                        .doesNotContain("org.springframework")
                        .doesNotContain("com.fasterxml.jackson")
                        .doesNotContain("jakarta.persistence");
            }
        }
    }

    @Test
    void catalogContainsAllRealDatasheetFamilies() {
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.DEHUMIDIFIER)).hasSizeGreaterThanOrEqualTo(6);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.DHW_HEAT_PUMP)).hasSize(6);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.AIR_CONDITIONING_DUCT)).hasSize(8);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.AIR_CONDITIONING_SPLIT)).hasSize(4);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.BUFFER_TANK)).hasSize(3);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.PUMP_GROUP)).hasSizeGreaterThanOrEqualTo(4);
        assertThat(EquipmentCatalog.byCategory(EquipmentCategory.PIPE_INSULATION)).hasSize(1);
    }

    @Test
    void sizesMultiFloorHouseLikeRr17WithZeroTokens() {
        SizingInput rr17Like = new SizingInput(
                185.0,  // conditioned area m²
                4,      // 4 bedrooms (H_Habitación 1..4) -> 5 occupants -> 140 L/day -> HYDREA 200
                4,      // 4 bathrooms
                10.2,   // heating demand kW
                9.25,   // cooling demand kW
                7.6,    // radiant heating kW
                5.4,    // radiant cooling kW
                3.85,   // cooling deficit kW
                48.0,   // total circuit flow l/min (2.88 m³/h)
                72.0,   // max circuit pressure drop kPa
                13.0,   // summer supply water °C
                12.0    // dew point °C
        );

        EquipmentSizingResult result = EquipmentSizingService.recommend(rr17Like);

        assertThat(result.llmTokensUsed()).isZero();
        assertThat(result.detectedBedrooms()).isEqualTo(4);
        assertThat(result.estimatedOccupants()).isEqualTo(5.0);
        assertThat(result.dhwDailyDemandLiters60C()).isEqualTo(140);
        assertThat(result.totalHydraulicFlowM3h()).isEqualTo(2.88);
        assertThat(result.recommendations()).hasSize(7);

        EquipmentRecommendation dehum = findByCategory(result, EquipmentCategory.DEHUMIDIFIER);
        assertThat(dehum.quantity()).isEqualTo(2);
        assertThat(dehum.primary().manufacturer()).isEqualTo("HiDew");
        assertThat(dehum.primary().model()).startsWith("RO ");

        EquipmentRecommendation dhw = findByCategory(result, EquipmentCategory.DHW_HEAT_PUMP);
        assertThat(dhw.primary().id()).isEqualTo("domusa-hydrea-200");
        assertThat(dhw.alternative().id()).isEqualTo("climer-eh200");

        EquipmentRecommendation acDuct = findByCategory(result, EquipmentCategory.AIR_CONDITIONING_DUCT);
        assertThat(acDuct.primary().manufacturer()).isEqualTo("Ferroli");
        assertThat(acDuct.primary().coolingKw()).isGreaterThanOrEqualTo(10.6);

        EquipmentRecommendation buffer = findByCategory(result, EquipmentCategory.BUFFER_TANK);
        assertThat(buffer.primary().id()).isEqualTo("ferco-ina100h");

        EquipmentRecommendation pump = findByCategory(result, EquipmentCategory.PUMP_GROUP);
        assertThat(pump.primary().id()).isEqualTo("imp-nmt-neo-25-100-3w");

        EquipmentRecommendation insulation = findByCategory(result, EquipmentCategory.PIPE_INSULATION);
        assertThat(insulation.primary().id()).isEqualTo("kflex-st-plus-25");
    }

    @Test
    void sizesSmallApartmentCompactly() {
        SizingInput apartment = new SizingInput(
                62.0, 2, 1, 3.4, 3.1, 3.2, 2.7, 0.4, 14.0, 28.0, 14.0, 11.5
        );

        EquipmentSizingResult result = EquipmentSizingService.recommend(apartment);

        assertThat(findByCategory(result, EquipmentCategory.DEHUMIDIFIER).quantity()).isEqualTo(1);
        assertThat(findByCategory(result, EquipmentCategory.DHW_HEAT_PUMP).primary().id()).isEqualTo("domusa-hydrea-150");
        assertThat(findByCategory(result, EquipmentCategory.BUFFER_TANK).primary().id()).isEqualTo("ferco-ina50h");
        assertThat(findByCategory(result, EquipmentCategory.PUMP_GROUP).primary().id()).isEqualTo("imp-nmt-neo-25-60-3w");
    }

    private static EquipmentRecommendation findByCategory(EquipmentSizingResult result, EquipmentCategory cat) {
        return result.recommendations().stream()
                .filter(r -> r.category() == cat)
                .findFirst()
                .orElseThrow();
    }
}
