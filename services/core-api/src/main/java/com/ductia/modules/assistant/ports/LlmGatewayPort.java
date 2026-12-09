package com.ductia.modules.assistant.ports;

public interface LlmGatewayPort {

    boolean isConfigured();

    LlmCompletion complete(String systemPrompt, String userPrompt);

    record LlmCompletion(
            String text,
            String model,
            int promptTokens,
            int completionTokens
    ) {
        public int totalTokens() {
            return promptTokens + completionTokens;
        }
    }
}
