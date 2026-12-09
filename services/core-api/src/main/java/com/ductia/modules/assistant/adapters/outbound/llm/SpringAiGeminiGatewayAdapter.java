package com.ductia.modules.assistant.adapters.outbound.llm;

import com.ductia.modules.assistant.ports.LlmGatewayPort;
import com.ductia.shared.config.DuctiaProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.metadata.Usage;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Component;

// NOTE(learning-es): Adaptador Outbound centralizado de Spring AI + Google Gemini.
// Ningún otro módulo llama a Gemini directamente. Si no hay `GEMINI_API_KEY` configurada,
// la app arranca perfectamente en modo 0-tokens determinista sin romper el arranque local.
@Component
public class SpringAiGeminiGatewayAdapter implements LlmGatewayPort {

    private static final Logger log = LoggerFactory.getLogger(SpringAiGeminiGatewayAdapter.class);

    private final ChatClient chatClient;
    private final String defaultModel;

    public SpringAiGeminiGatewayAdapter(
            ObjectProvider<ChatModel> chatModelProvider,
            DuctiaProperties properties
    ) {
        this.defaultModel = properties.finops().defaultModel();
        ChatModel chatModel = chatModelProvider.getIfAvailable();
        this.chatClient = chatModel != null ? ChatClient.builder(chatModel).build() : null;
    }

    @Override
    public boolean isConfigured() {
        return chatClient != null;
    }

    @Override
    public LlmCompletion complete(String systemPrompt, String userPrompt) {
        if (chatClient == null) {
            return new LlmCompletion(
                    "Modo determinista (0 tokens): Google Gemini aún no está activado en este entorno. "
                            + "Para activar 'Habla con el plano' con Spring AI + Gemini, arranca con "
                            + "`GEMINI_API_KEY=<tu_clave> DUCTIA_AI_CHAT_MODEL=google-genai`.",
                    "none (0-token mode)",
                    0,
                    0
            );
        }

        ChatResponse response = chatClient.prompt()
                .system(systemPrompt)
                .user(userPrompt)
                .call()
                .chatResponse();

        String content = response != null && response.getResult() != null
                ? response.getResult().getOutput().getText()
                : "";
        int promptTokens = 0;
        int completionTokens = 0;
        if (response != null && response.getMetadata() != null && response.getMetadata().getUsage() != null) {
            Usage usage = response.getMetadata().getUsage();
            promptTokens = usage.getPromptTokens() != null ? usage.getPromptTokens() : 0;
            completionTokens = usage.getCompletionTokens() != null ? usage.getCompletionTokens() : 0;
        }
        log.info("Spring AI Gemini call completed [model={}, promptTokens={}, completionTokens={}]",
                defaultModel, promptTokens, completionTokens);
        return new LlmCompletion(content, defaultModel, promptTokens, completionTokens);
    }
}
