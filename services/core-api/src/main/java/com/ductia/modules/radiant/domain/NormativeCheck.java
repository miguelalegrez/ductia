package com.ductia.modules.radiant.domain;

public record NormativeCheck(
        String code,
        String title,
        ComplianceStatus status,
        String reference,
        String detail
) {}
