package com.ductia;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class CoreApiWebTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void healthEndpointReturnsCoreApiMetadata() throws Exception {
        mockMvc.perform(get("/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ok"))
                .andExpect(jsonPath("$.service").value("ductia-core-api"))
                .andExpect(jsonPath("$.llmEnabled").value(false));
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
}
