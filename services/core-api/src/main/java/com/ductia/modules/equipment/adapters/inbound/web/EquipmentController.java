package com.ductia.modules.equipment.adapters.inbound.web;

import com.ductia.modules.equipment.application.RecommendEquipmentUseCase;
import com.ductia.modules.equipment.domain.EquipmentSizingResult;
import com.ductia.modules.equipment.domain.EquipmentSpec;
import com.ductia.modules.equipment.domain.SizingInput;
import java.util.List;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/equipment")
public class EquipmentController {

    private static final MediaType JSON_UTF8 = MediaType.parseMediaType("application/json;charset=UTF-8");

    private final RecommendEquipmentUseCase useCase;

    public EquipmentController(RecommendEquipmentUseCase useCase) {
        this.useCase = useCase;
    }

    @GetMapping(value = "/catalog", produces = "application/json;charset=UTF-8")
    public ResponseEntity<List<EquipmentSpec>> catalog() {
        return ResponseEntity.ok().contentType(JSON_UTF8).body(useCase.listCatalog());
    }

    @PostMapping(
            value = "/recommend",
            consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = "application/json;charset=UTF-8"
    )
    public ResponseEntity<EquipmentSizingResult> recommend(@RequestBody SizingRequest req) {
        SizingInput input = new SizingInput(
                req.conditionedAreaM2(),
                req.bedroomCount(),
                req.bathroomCount(),
                req.totalHeatingDemandKw(),
                req.totalCoolingDemandKw(),
                req.radiantHeatingKw(),
                req.radiantCoolingKw(),
                req.coolingDeficitKw(),
                req.totalCircuitFlowLMin(),
                req.maxCircuitPressureDropKpa(),
                req.summerSupplyWaterC() > 0 ? req.summerSupplyWaterC() : 13.0,
                req.dewPointC() > 0 ? req.dewPointC() : 12.0
        );
        return ResponseEntity.ok().contentType(JSON_UTF8).body(useCase.recommend(input));
    }

    public record SizingRequest(
            double conditionedAreaM2,
            int bedroomCount,
            int bathroomCount,
            double totalHeatingDemandKw,
            double totalCoolingDemandKw,
            double radiantHeatingKw,
            double radiantCoolingKw,
            double coolingDeficitKw,
            double totalCircuitFlowLMin,
            double maxCircuitPressureDropKpa,
            double summerSupplyWaterC,
            double dewPointC
    ) {}
}
