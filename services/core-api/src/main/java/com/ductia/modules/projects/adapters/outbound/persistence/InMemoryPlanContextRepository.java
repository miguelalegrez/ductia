package com.ductia.modules.projects.adapters.outbound.persistence;

import com.ductia.modules.projects.domain.PlanContextSummary;
import com.ductia.modules.projects.ports.PlanContextRepository;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.stereotype.Repository;

@Repository
public class InMemoryPlanContextRepository implements PlanContextRepository {

    private final ConcurrentHashMap<String, PlanContextSummary> store = new ConcurrentHashMap<>();

    @Override
    public void save(PlanContextSummary summary) {
        store.put(key(summary.tenantId(), summary.planId()), summary);
    }

    @Override
    public Optional<PlanContextSummary> findByTenantAndPlanId(String tenantId, String planId) {
        return Optional.ofNullable(store.get(key(tenantId, planId)));
    }

    private static String key(String tenantId, String planId) {
        return tenantId + "::" + planId;
    }
}
