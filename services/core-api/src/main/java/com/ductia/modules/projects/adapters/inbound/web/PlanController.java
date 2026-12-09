package com.ductia.modules.projects.adapters.inbound.web;

import com.ductia.modules.projects.application.PlanWorkflowService;
import com.ductia.modules.projects.ports.CadWorkerPort;
import java.io.IOException;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/v1/plans")
public class PlanController {

    private static final String DEFAULT_TENANT = "default-tenant";
    private static final MediaType JSON_UTF8 = MediaType.parseMediaType("application/json;charset=UTF-8");
    private static final MediaType SVG_UTF8 = MediaType.parseMediaType("image/svg+xml;charset=UTF-8");

    private final PlanWorkflowService workflowService;

    public PlanController(PlanWorkflowService workflowService) {
        this.workflowService = workflowService;
    }

    @PostMapping(value = "/upload", produces = "application/json;charset=UTF-8")
    public ResponseEntity<String> uploadDxf(
            @RequestParam("file") MultipartFile file,
            @RequestHeader(value = "X-Tenant-Id", defaultValue = DEFAULT_TENANT) String tenantId
    ) throws IOException {
        String body = workflowService.uploadPlan(tenantId, file.getOriginalFilename(), file.getBytes());
        return ResponseEntity.ok().contentType(JSON_UTF8).body(body);
    }

    @PostMapping(value = "/load-sample", produces = "application/json;charset=UTF-8")
    public ResponseEntity<String> loadSample(
            @RequestHeader(value = "X-Tenant-Id", defaultValue = DEFAULT_TENANT) String tenantId
    ) {
        String body = workflowService.loadSamplePlan(tenantId);
        return ResponseEntity.ok().contentType(JSON_UTF8).body(body);
    }

    @PostMapping(
            value = "/{planId}/design",
            consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = "application/json;charset=UTF-8"
    )
    public ResponseEntity<String> designRadiant(
            @PathVariable String planId,
            @RequestBody String requestJson,
            @RequestHeader(value = "X-Tenant-Id", defaultValue = DEFAULT_TENANT) String tenantId
    ) {
        String body = workflowService.runRadiantDesign(tenantId, planId, requestJson);
        return ResponseEntity.ok().contentType(JSON_UTF8).body(body);
    }

    @GetMapping(value = "/{planId}/preview.svg", produces = "image/svg+xml;charset=UTF-8")
    public ResponseEntity<String> previewSvg(@PathVariable String planId) {
        return ResponseEntity.ok()
                .contentType(SVG_UTF8)
                .body(workflowService.previewSvg(planId));
    }

    @GetMapping(value = "/{planId}/export.dxf", produces = "application/dxf")
    public ResponseEntity<byte[]> exportDxf(@PathVariable String planId) {
        CadWorkerPort.ExportedDxf exported = workflowService.exportDxf(planId);
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.valueOf("application/dxf"));
        headers.setContentDisposition(ContentDisposition.attachment().filename(exported.filename()).build());
        return ResponseEntity.ok().headers(headers).body(exported.bytes());
    }
}
