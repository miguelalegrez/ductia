package com.ductia.modules.assistant.ports;

import com.ductia.modules.assistant.domain.TokenUsageRecord;
import java.util.List;

public interface TokenLedgerPort {
    void record(TokenUsageRecord usage);

    double planSpentEur(String tenantId, String planId);

    double tenantSpentEur(String tenantId);

    long tenantTotalTokens(String tenantId);

    List<TokenUsageRecord> recordsForTenant(String tenantId);
}
