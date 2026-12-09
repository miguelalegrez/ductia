package com.ductia.modules.projects.ports;

import com.ductia.modules.projects.domain.PlanContextSummary;
import java.util.Optional;

public interface PlanContextRepository {
    void save(PlanContextSummary summary);

    Optional<PlanContextSummary> findByTenantAndPlanId(String tenantId, String planId);
}
