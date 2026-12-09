package com.ductia.modules.projects.ports;

// NOTE(learning-es): Puerto Outbound Hexagonal hacia el worker aislado de CAD (`cad-worker`).
// La aplicación Spring Boot habla contra esta interfaz sin acoplarse a HTTP ni a `ezdxf`.
public interface CadWorkerPort {

    boolean isHealthy();

    String uploadDxf(String filename, byte[] dxfBytes);

    String loadSampleDxf();

    String runRadiantDesign(String planId, String designRequestJson);

    String fetchPreviewSvg(String planId);

    ExportedDxf exportDxf(String planId);

    record ExportedDxf(String filename, byte[] bytes) {}
}
