package com.ductia.modules.projects.adapters.outbound.cadworker;

import com.ductia.modules.projects.ports.CadWorkerPort;
import com.ductia.shared.config.DuctiaProperties;
import com.ductia.shared.error.CadValidationException;
import com.ductia.shared.error.DuctiaException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.http.converter.StringHttpMessageConverter;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

// NOTE(learning-es): Adaptador Outbound que comunica `core-api` (Java 21) con `cad-worker`
// (Python `ezdxf`/`shapely`) usando `RestClient` moderno de Spring 6.1+ con UTF-8 forzado
// (evita que acentos y ñ como "Habitación" o "Baño" se corrompan por defecto en ISO-8859-1).
@Component
public class RestClientCadWorkerAdapter implements CadWorkerPort {

    private final RestClient restClient;

    public RestClientCadWorkerAdapter(DuctiaProperties properties) {
        int timeoutSec = Math.max(5, properties.cadWorker().timeoutSeconds());
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(5));
        factory.setReadTimeout(Duration.ofSeconds(timeoutSec));

        this.restClient = RestClient.builder()
                .baseUrl(properties.cadWorker().baseUrl())
                .requestFactory(factory)
                .messageConverters(converters -> {
                    converters.removeIf(StringHttpMessageConverter.class::isInstance);
                    converters.addFirst(new StringHttpMessageConverter(StandardCharsets.UTF_8));
                })
                .build();
    }

    @Override
    public boolean isHealthy() {
        try {
            ResponseEntity<String> res = restClient.get()
                    .uri("/health")
                    .retrieve()
                    .toEntity(String.class);
            return res.getStatusCode().is2xxSuccessful();
        } catch (RestClientException ex) {
            return false;
        }
    }

    @Override
    public String uploadDxf(String filename, byte[] dxfBytes) {
        ByteArrayResource resource = new ByteArrayResource(dxfBytes) {
            @Override
            public String getFilename() {
                return filename;
            }
        };
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", resource);
        try {
            return restClient.post()
                    .uri("/api/v1/plans/upload")
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(body)
                    .retrieve()
                    .body(String.class);
        } catch (HttpClientErrorException ex) {
            throw new CadValidationException(ex.getResponseBodyAsString());
        } catch (RestClientException ex) {
            throw new DuctiaException("CAD worker unavailable during DXF upload: " + ex.getMessage(), ex);
        }
    }

    @Override
    public String loadSampleDxf() {
        try {
            return restClient.post()
                    .uri("/api/v1/plans/load-sample")
                    .retrieve()
                    .body(String.class);
        } catch (RestClientException ex) {
            throw new DuctiaException("CAD worker unavailable loading sample: " + ex.getMessage(), ex);
        }
    }

    @Override
    public String runRadiantDesign(String planId, String designRequestJson) {
        try {
            return restClient.post()
                    .uri("/api/v1/plans/{planId}/design", planId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(designRequestJson)
                    .retrieve()
                    .body(String.class);
        } catch (HttpClientErrorException ex) {
            throw new CadValidationException(ex.getResponseBodyAsString());
        } catch (RestClientException ex) {
            throw new DuctiaException("CAD worker unavailable during radiant design: " + ex.getMessage(), ex);
        }
    }

    @Override
    public String fetchPreviewSvg(String planId) {
        try {
            byte[] raw = restClient.get()
                    .uri("/api/v1/plans/{planId}/preview.svg", planId)
                    .retrieve()
                    .body(byte[].class);
            return raw != null ? new String(raw, StandardCharsets.UTF_8) : "";
        } catch (RestClientException ex) {
            throw new DuctiaException("CAD worker unavailable rendering SVG: " + ex.getMessage(), ex);
        }
    }

    @Override
    public ExportedDxf exportDxf(String planId) {
        try {
            ResponseEntity<byte[]> response = restClient.get()
                    .uri("/api/v1/plans/{planId}/export.dxf", planId)
                    .retrieve()
                    .toEntity(byte[].class);
            ContentDisposition cd = response.getHeaders().getContentDisposition();
            String filename = cd.getFilename() != null ? cd.getFilename() : "DUCTIA_" + planId + ".dxf";
            byte[] bytes = response.getBody() != null ? response.getBody() : new byte[0];
            return new ExportedDxf(filename, bytes);
        } catch (HttpClientErrorException ex) {
            throw new CadValidationException(ex.getResponseBodyAsString());
        } catch (RestClientException ex) {
            throw new DuctiaException("CAD worker unavailable exporting DXF: " + ex.getMessage(), ex);
        }
    }
}
