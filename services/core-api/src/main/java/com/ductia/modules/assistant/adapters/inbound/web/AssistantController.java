package com.ductia.modules.assistant.adapters.inbound.web;

import com.ductia.modules.assistant.application.AskPlanAssistantUseCase;
import com.ductia.modules.assistant.domain.AssistantAnswer;
import com.ductia.modules.assistant.ports.TokenLedgerPort;
import com.ductia.shared.config.DuctiaProperties;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class AssistantController {

    private static final String DEFAULT_TENANT = "default-tenant";

    private final AskPlanAssistantUseCase askUseCase;
    private final TokenLedgerPort tokenLedger;
    private final DuctiaProperties properties;

    public AssistantController(
            AskPlanAssistantUseCase askUseCase,
            TokenLedgerPort tokenLedger,
            DuctiaProperties properties
    ) {
        this.askUseCase = askUseCase;
        this.tokenLedger = tokenLedger;
        this.properties = properties;
    }

    public record AskRequest(@NotBlank String question) {}

    @PostMapping("/api/v1/plans/{planId}/ask")
    public AssistantAnswer askPlan(
            @PathVariable String planId,
            @Valid @RequestBody AskRequest body,
            @RequestHeader(value = "X-Tenant-Id", defaultValue = DEFAULT_TENANT) String tenantId
    ) {
        return askUseCase.ask(tenantId, planId, body.question());
    }

    @GetMapping("/api/v1/finops/usage")
    public Map<String, Object> finopsUsage(
            @RequestHeader(value = "X-Tenant-Id", defaultValue = DEFAULT_TENANT) String tenantId
    ) {
        double spent = tokenLedger.tenantSpentEur(tenantId);
        double limit = properties.finops().maxCostPerTenantMonthEur();
        return Map.of(
                "tenantId", tenantId,
                "totalTokens", tokenLedger.tenantTotalTokens(tenantId),
                "spentEur", spent,
                "monthlyLimitEur", limit,
                "planLimitEur", properties.finops().maxCostPerPlanEur(),
                "requestLimitEur", properties.finops().maxCostPerRequestEur(),
                "model", properties.finops().defaultModel()
        );
    }
}
