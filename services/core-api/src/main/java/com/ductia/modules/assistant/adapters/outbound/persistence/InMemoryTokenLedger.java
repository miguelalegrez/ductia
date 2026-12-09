package com.ductia.modules.assistant.adapters.outbound.persistence;

import com.ductia.modules.assistant.domain.TokenUsageRecord;
import com.ductia.modules.assistant.ports.TokenLedgerPort;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import org.springframework.stereotype.Repository;

@Repository
public class InMemoryTokenLedger implements TokenLedgerPort {

    private final CopyOnWriteArrayList<TokenUsageRecord> entries = new CopyOnWriteArrayList<>();

    @Override
    public void record(TokenUsageRecord usage) {
        entries.add(usage);
    }

    @Override
    public double planSpentEur(String tenantId, String planId) {
        return entries.stream()
                .filter(e -> e.tenantId().equals(tenantId) && e.planId().equals(planId))
                .mapToDouble(TokenUsageRecord::estimatedCostEur)
                .sum();
    }

    @Override
    public double tenantSpentEur(String tenantId) {
        return entries.stream()
                .filter(e -> e.tenantId().equals(tenantId))
                .mapToDouble(TokenUsageRecord::estimatedCostEur)
                .sum();
    }

    @Override
    public long tenantTotalTokens(String tenantId) {
        return entries.stream()
                .filter(e -> e.tenantId().equals(tenantId))
                .mapToLong(TokenUsageRecord::totalTokens)
                .sum();
    }

    @Override
    public List<TokenUsageRecord> recordsForTenant(String tenantId) {
        return entries.stream()
                .filter(e -> e.tenantId().equals(tenantId))
                .toList();
    }
}
