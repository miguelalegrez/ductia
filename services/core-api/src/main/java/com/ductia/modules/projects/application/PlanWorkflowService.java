package com.ductia.modules.projects.application;

import com.ductia.modules.projects.domain.PlanContextSummary;
import com.ductia.modules.projects.ports.CadWorkerPort;
import com.ductia.modules.projects.ports.PlanContextRepository;
import com.ductia.shared.config.DuctiaProperties;
import com.ductia.shared.error.CadValidationException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.List;
import org.springframework.stereotype.Service;

// NOTE(learning-es): Caso de uso principal de orquestación en Spring Boot.
// Aplica validación defensiva en la frontera, delega geometría a `CadWorkerPort` y almacena
// un resumen compacto (< 2k tokens) por `tenantId` + `planId` para el agente Spring AI.
@Service
public class PlanWorkflowService {

    private final CadWorkerPort cadWorker;
    private final PlanContextRepository contextRepo;
    private final DuctiaProperties properties;
    private final ObjectMapper objectMapper;

    public PlanWorkflowService(
            CadWorkerPort cadWorker,
            PlanContextRepository contextRepo,
            DuctiaProperties properties,
            ObjectMapper objectMapper
    ) {
        this.cadWorker = cadWorker;
        this.contextRepo = contextRepo;
        this.properties = properties;
        this.objectMapper = objectMapper;
    }

    public String uploadPlan(String tenantId, String filename, byte[] bytes) {
        if (filename == null || !filename.toLowerCase().endsWith(".dxf")) {
            throw new CadValidationException("Only '.dxf' files are supported.");
        }
        if (bytes == null || bytes.length == 0) {
            throw new CadValidationException("Uploaded DXF file is empty.");
        }
        if (bytes.length > properties.security().maxDxfSizeBytes()) {
            throw new CadValidationException("DXF file exceeds maximum allowed byte size.");
        }
        String json = cadWorker.uploadDxf(filename, bytes);
        cacheInspectSummary(tenantId, json);
        return json;
    }

    public String loadSamplePlan(String tenantId) {
        String json = cadWorker.loadSampleDxf();
        cacheInspectSummary(tenantId, json);
        return json;
    }

    public String runRadiantDesign(String tenantId, String planId, String requestJson) {
        String json = cadWorker.runRadiantDesign(planId, requestJson);
        cacheDesignSummary(tenantId, json);
        return json;
    }

    public String previewSvg(String planId) {
        return cadWorker.fetchPreviewSvg(planId);
    }

    public CadWorkerPort.ExportedDxf exportDxf(String planId) {
        return cadWorker.exportDxf(planId);
    }

    private void cacheInspectSummary(String tenantId, String inspectJson) {
        try {
            JsonNode root = objectMapper.readTree(inspectJson);
            String planId = root.path("plan_id").asText();
            if (planId.isBlank()) {
                return;
            }
            List<String> rooms = new ArrayList<>();
            for (JsonNode r : root.path("rooms")) {
                rooms.add(String.format("%s (%.2f m2)", r.path("name").asText(), r.path("area_m2").asDouble()));
            }
            List<String> warnings = new ArrayList<>();
            for (JsonNode w : root.path("warnings")) {
                warnings.add(w.asText());
            }
            contextRepo.save(new PlanContextSummary(
                    planId,
                    tenantId,
                    root.path("source_name").asText("plan.dxf"),
                    root.path("effective_units").asText("m"),
                    root.path("room_count").asInt(0),
                    root.path("total_area_m2").asDouble(0.0),
                    null, null, null, null, null, null, null,
                    rooms,
                    warnings
            ));
        } catch (Exception ignored) {
            // Non-blocking: assistant summary caching never breaks deterministic CAD flow
        }
    }

    private void cacheDesignSummary(String tenantId, String designJson) {
        try {
            JsonNode root = objectMapper.readTree(designJson);
            String planId = root.path("plan_id").asText();
            if (planId.isBlank()) {
                return;
            }
            JsonNode s = root.path("summary");
            List<String> rooms = new ArrayList<>();
            for (JsonNode r : root.path("rooms")) {
                if (!r.path("included").asBoolean(true)) {
                    continue;
                }
                rooms.add(String.format(
                        "%s: %.2f m2, active=%.2f m2 (%.1f%%), heat=%.0fW/%.0fW, cool=%.0fW/%.0fW, panels=%d",
                        r.path("room_name").asText(),
                        r.path("room_area_m2").asDouble(),
                        r.path("active_area_m2").asDouble(),
                        r.path("active_ratio_pct").asDouble(),
                        r.path("heating_power_w").asDouble(),
                        r.path("estimated_heating_load_w").asDouble(),
                        r.path("cooling_power_w").asDouble(),
                        r.path("estimated_cooling_load_w").asDouble(),
                        r.path("panel_count").asInt()
                ));
            }
            List<String> warnings = new ArrayList<>();
            for (JsonNode w : root.path("warnings")) {
                warnings.add(w.asText());
            }
            contextRepo.save(new PlanContextSummary(
                    planId,
                    tenantId,
                    root.path("source_name").asText("plan.dxf"),
                    root.path("effective_units").asText("m"),
                    rooms.size(),
                    s.path("total_conditioned_area_m2").asDouble(0.0),
                    s.path("total_active_area_m2").asDouble(0.0),
                    s.path("global_active_ratio_pct").asDouble(0.0),
                    s.path("total_panels").asInt(0),
                    s.path("total_circuits").asInt(0),
                    s.path("total_heating_w").asDouble(0.0),
                    s.path("total_cooling_w").asDouble(0.0),
                    s.path("dew_point_c").asDouble(0.0),
                    rooms,
                    warnings
            ));
        } catch (Exception ignored) {
            // Non-blocking
        }
    }
}
