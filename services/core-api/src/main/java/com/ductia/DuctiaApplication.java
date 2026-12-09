package com.ductia;

import com.ductia.shared.config.DuctiaProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

// NOTE(learning-es): Punto de entrada de `ductia-core-api` (Java 21 + Spring Boot 3.5).
// Orquesta el SaaS (proyectos, normativa RITE/CTE y Spring AI Google Gemini) delegando
// únicamente el trabajo pesado de DXF/Shapely al worker aislado Python (`cad-worker`).
@SpringBootApplication
@EnableConfigurationProperties(DuctiaProperties.class)
public class DuctiaApplication {

    public static void main(String[] args) {
        SpringApplication.run(DuctiaApplication.class, args);
    }
}
