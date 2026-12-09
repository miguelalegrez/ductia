package com.ductia.modules.equipment.application;

import com.ductia.modules.equipment.domain.EquipmentCatalog;
import com.ductia.modules.equipment.domain.EquipmentSizingResult;
import com.ductia.modules.equipment.domain.EquipmentSizingService;
import com.ductia.modules.equipment.domain.EquipmentSpec;
import com.ductia.modules.equipment.domain.SizingInput;
import java.util.List;
import org.springframework.stereotype.Service;

// NOTE(learning-es): Caso de uso de aplicación que adapta la entrada REST al dominio puro
// `EquipmentSizingService`. 100 % determinista (0 tokens de IA).
@Service
public class RecommendEquipmentUseCase {

    public List<EquipmentSpec> listCatalog() {
        return EquipmentCatalog.all();
    }

    public EquipmentSizingResult recommend(SizingInput input) {
        return EquipmentSizingService.recommend(input);
    }
}
