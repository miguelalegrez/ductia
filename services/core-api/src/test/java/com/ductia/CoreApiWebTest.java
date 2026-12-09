package com.ductia;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.ductia.modules.projects.ports.CadWorkerPort;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class CoreApiWebTest {

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private CadWorkerPort cadWorkerPort;

    @Test
    void healthEndpointReturnsCoreApiMetadata() throws Exception {
        when(cadWorkerPort.isHealthy()).thenReturn(true);
        mockMvc.perform(get("/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ok"))
                .andExpect(jsonPath("$.service").value("ductia-core-api"))
                .andExpect(jsonPath("$.cadWorker").value("up"))
                .andExpect(jsonPath("$.llmEnabled").value(false));
    }

    @Test
    void previewSvgPreservesSpanishAccentsAndEnyeInUtf8() throws Exception {
        String svg = "<svg><text>Habitación 1 · Baño 2 · 14.3 m²</text></svg>";
        when(cadWorkerPort.fetchPreviewSvg("p-es")).thenReturn(svg);

        mockMvc.perform(get("/api/v1/plans/p-es/preview.svg"))
                .andExpect(status().isOk())
                .andExpect(content().contentType("image/svg+xml;charset=UTF-8"))
                .andExpect(content().string(svg));
    }

    @Test
    void uploadRejectsNonDxfExtensionBeforeCallingCadWorker() throws Exception {
        MockMultipartFile badFile = new MockMultipartFile(
                "file", "script.exe", "application/octet-stream", "MZ".getBytes()
        );
        mockMvc.perform(multipart("/api/v1/plans/upload").file(badFile))
                .andExpect(status().isUnprocessableEntity())
                .andExpect(jsonPath("$.detail").value("Only '.dxf' files are supported."));
    }

    @Test
    void finopsUsageEndpointReturnsZeroTokensByDefault() throws Exception {
        mockMvc.perform(get("/api/v1/finops/usage"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalTokens").value(0))
                .andExpect(jsonPath("$.planLimitEur").value(0.30));
    }

    @Test
    void equipmentRecommendEndpointReturnsDeterministicUtf8Recommendations() throws Exception {
        String payload = """
                {
                  "conditionedAreaM2": 185.0,
                  "bedroomCount": 4,
                  "bathroomCount": 4,
                  "totalHeatingDemandKw": 10.2,
                  "totalCoolingDemandKw": 9.25,
                  "radiantHeatingKw": 7.6,
                  "radiantCoolingKw": 5.4,
                  "coolingDeficitKw": 3.85,
                  "totalCircuitFlowLMin": 48.0,
                  "maxCircuitPressureDropKpa": 72.0,
                  "summerSupplyWaterC": 13.0,
                  "dewPointC": 12.0
                }
                """;
        mockMvc.perform(post("/api/v1/equipment/recommend")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(content().contentType("application/json;charset=UTF-8"))
                .andExpect(jsonPath("$.llmTokensUsed").value(0))
                .andExpect(jsonPath("$.dhwDailyDemandLiters60C").value(140))
                .andExpect(jsonPath("$.recommendations.length()").value(7))
                .andExpect(jsonPath("$.recommendations[0].categoryLabel").value("Deshumidificación radiante"))
                .andExpect(jsonPath("$.recommendations[1].primary.manufacturer").value("Domusa Teknik"));
    }
}
