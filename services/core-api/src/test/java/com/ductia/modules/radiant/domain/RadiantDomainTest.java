package com.ductia.modules.radiant.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;

class RadiantDomainTest {

    @Test
    void gypsumPanelMatchesCertifiedEn14037AndEn14240LabPoints() {
        PanelSpec spec = PanelCatalog.of(PanelType.GYPSUM_2000);

        // 40/37 C (mean 38.5 C) vs 22 C -> dT = 16.5 K => 71.1 W/m2
        assertThat(spec.heatingWPerM2(38.5, 22.0)).isCloseTo(71.1, within(0.2));
        // 13/15 C (mean 14.0 C) vs 23 C -> dTheta = 9.0 K => 52.9 W/m2
        assertThat(spec.coolingWPerM2(14.0, 23.0)).isCloseTo(52.9, within(0.2));
    }

    @Test
    void aluminum600MatchesCertifiedLabPoints() {
        PanelSpec spec = PanelCatalog.of(PanelType.ALU_600);

        assertThat(spec.heatingWPerM2(38.5, 22.0)).isCloseTo(69.1, within(0.2));
        assertThat(spec.coolingWPerM2(14.0, 23.0)).isCloseTo(43.5, within(0.2));
        assertThat(spec.pressureDropPa(20.0)).isPositive();
    }

    @Test
    void magnusDewPointAndRiteComplianceDetectCondensationRisk() {
        assertThat(RiteComplianceEvaluator.computeDewPointC(23.0, 50.0)).isCloseTo(12.02, within(0.1));
        assertThat(RiteComplianceEvaluator.computeDewPointC(23.0, 60.0)).isCloseTo(14.82, within(0.1));

        RiteComplianceEvaluator.EvaluationResult eval = RiteComplianceEvaluator.evaluate(
                23.0, 60.0, 13.0, 22.0, 8500.0, 6000.0, 10.8, 6
        );
        NormativeCheck cond = eval.checks().stream()
                .filter(c -> c.code().equals("RITE-CONDENSATION"))
                .findFirst().orElseThrow();
        NormativeCheck docs = eval.checks().stream()
                .filter(c -> c.code().equals("RITE-DOCS"))
                .findFirst().orElseThrow();

        assertThat(cond.status()).isEqualTo(ComplianceStatus.ALERT);
        assertThat(docs.detail()).contains("Memoria Técnica");
    }

    @Test
    void domainPackagesContainZeroSpringOrFrameworkImports() throws IOException {
        List<Path> domainDirs = List.of(
                Path.of("src/main/java/com/ductia/modules/radiant/domain"),
                Path.of("src/main/java/com/ductia/modules/assistant/domain"),
                Path.of("src/main/java/com/ductia/modules/projects/domain")
        );
        List<String> forbiddenPrefixes = List.of(
                "import org.springframework.",
                "import jakarta.persistence.",
                "import com.fasterxml."
        );
        for (Path dir : domainDirs) {
            try (var stream = Files.list(dir)) {
                for (Path file : stream.filter(p -> p.toString().endsWith(".java")).toList()) {
                    String content = Files.readString(file);
                    for (String forbidden : forbiddenPrefixes) {
                        assertThat(content)
                                .as("Forbidden framework import in %s", file)
                                .doesNotContain(forbidden);
                    }
                }
            }
        }
    }
}
