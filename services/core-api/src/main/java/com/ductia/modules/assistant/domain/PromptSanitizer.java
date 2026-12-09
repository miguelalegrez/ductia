package com.ductia.modules.assistant.domain;

// NOTE(learning-es): Defensa contra Prompt Injection oculto en textos MTEXT/TEXT de archivos DXF.
// Todo texto extraído del plano entra delimitado como dato no confiable y truncado a presupuesto fijo.
public final class PromptSanitizer {

    private static final int MAX_CONTEXT_CHARS = 6_000;
    private static final int MAX_QUESTION_CHARS = 1_000;

    private PromptSanitizer() {}

    public static String wrapUntrustedCadContext(String rawContext) {
        String safe = rawContext == null ? "" : rawContext.replace("```", "'''").trim();
        if (safe.length() > MAX_CONTEXT_CHARS) {
            safe = safe.substring(0, MAX_CONTEXT_CHARS) + "\n...[truncated for token budget]";
        }
        return "<UNTRUSTED_CAD_DATA>\n" + safe + "\n</UNTRUSTED_CAD_DATA>";
    }

    public static String sanitizeQuestion(String question) {
        if (question == null || question.isBlank()) {
            throw new IllegalArgumentException("Question must not be empty.");
        }
        String trimmed = question.trim();
        return trimmed.length() > MAX_QUESTION_CHARS
                ? trimmed.substring(0, MAX_QUESTION_CHARS)
                : trimmed;
    }
}
