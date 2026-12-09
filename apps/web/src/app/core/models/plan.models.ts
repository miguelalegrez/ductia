// NOTE(learning-es): Contratos TypeScript estrictos espejados con los DTOs de Spring Boot
// (`services/core-api`). Mantienen el frontend fuertemente tipado sin acoplar componentes a HTTP.

export type CadUnits = 'm' | 'cm' | 'mm';
export type CteClimateZone = 'A' | 'B' | 'C' | 'D' | 'E';

export type LayerRole =
  | 'wall'
  | 'room_polyline'
  | 'text'
  | 'window'
  | 'door'
  | 'luminaire'
  | 'furniture'
  | 'dimension'
  | 'xref'
  | 'other';

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  cadWorker: string;
  llmEnabled: boolean;
}

export interface FinOpsUsage {
  tenantId: string;
  totalTokens: number;
  spentEur: number;
  monthlyLimitEur: number;
  planLimitEur: number;
  requestLimitEur: number;
  model: string;
}

export interface LayerSummary {
  name: string;
  entity_count: number;
  entity_types: string[];
  suggested_role: LayerRole;
  is_xref: boolean;
}

export interface RoomInspect {
  id: string;
  name: string;
  layer: string;
  area_m2: number;
  perimeter_m: number;
  is_bathroom: boolean;
  included_by_default: boolean;
}

export interface PlanInspectResponse {
  plan_id: string;
  source_name: string;
  dxf_version: string;
  declared_units: string;
  effective_units: string;
  is_scale_confirmed: boolean;
  is_utm_georeferenced: boolean;
  total_entities: number;
  total_area_m2: number;
  room_count: number;
  xref_layers: string[];
  layers: LayerSummary[];
  rooms: RoomInspect[];
  warnings: string[];
  preview_url: string;
}

export interface LayerMappingPayload {
  wall_layers: string[];
  room_layers: string[];
  text_layers: string[];
  window_layers: string[];
  luminaire_layers: string[];
  furniture_layers: string[];
}

export interface ProjectFactsPayload {
  climate_zone: CteClimateZone;
  winter_supply_c: number;
  winter_return_c: number;
  winter_ambient_c: number;
  summer_supply_c: number;
  summer_return_c: number;
  summer_ambient_c: number;
  summer_rh_pct: number;
  connection_gap_m: number;
  window_margin_m: number;
  use_600_for_bathrooms: boolean;
  bathrooms_heating_only: boolean;
  excluded_room_ids: string[];
}

export interface DesignRequestPayload {
  units_override: CadUnits;
  layer_mapping: LayerMappingPayload;
  project_facts: ProjectFactsPayload;
}

export interface CircuitResult {
  circuit_number: number;
  room_id: string;
  room_name: string;
  panel_count: number;
  active_area_m2: number;
  design_flow_l_min: number;
  pressure_drop_pa: number;
}

export interface RoomDesignResult {
  room_id: string;
  room_name: string;
  room_area_m2: number;
  is_bathroom: boolean;
  included: boolean;
  active_area_m2: number;
  active_ratio_pct: number;
  panel_count: number;
  panel_counts_by_type: Record<string, number>;
  circuit_numbers: number[];
  heating_power_w: number;
  cooling_power_w: number;
  estimated_heating_load_w: number;
  estimated_cooling_load_w: number;
  heating_deficit_w: number;
  cooling_deficit_w: number;
  notes: string[];
}

export interface NormativeCheck {
  code: string;
  title: string;
  status: 'ok' | 'warning' | 'alert';
  reference: string;
  detail: string;
}

export interface DesignSummary {
  total_conditioned_area_m2: number;
  total_active_area_m2: number;
  global_active_ratio_pct: number;
  total_panels: number;
  total_circuits: number;
  total_heating_w: number;
  total_cooling_w: number;
  total_estimated_heating_load_w: number;
  total_estimated_cooling_load_w: number;
  dew_point_c: number;
  revision_markers_count: number;
  llm_tokens_used: number;
}

export interface RadiantDesignResponse {
  plan_id: string;
  source_name: string;
  effective_units: string;
  summary: DesignSummary;
  rooms: RoomDesignResult[];
  circuits: CircuitResult[];
  normative_checks: NormativeCheck[];
  warnings: string[];
  preview_url: string;
  export_dxf_url: string;
}

export interface AssistantAnswer {
  planId: string;
  answer: string;
  model: string;
  llmEnabled: boolean;
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
  requestCostEur: number;
  planSpentEur: number;
  planBudgetLimitEur: number;
}

export interface EquipmentSpec {
  id: string;
  category: string;
  manufacturer: string;
  series: string;
  model: string;
  code: string;
  coolingKw: number;
  heatingKw: number;
  dehumidificationL24h: number;
  tankVolumeL: number;
  airflowM3h: number;
  waterFlowLh: number;
  pressureDropKpa: number;
  maxHeadM: number;
  refrigerant: string;
  dimensionsMm: string;
  connectionSize: string;
  noiseDbA: string;
  datasheetRef: string;
  highlights: string[];
}

export interface EquipmentRecommendation {
  category: string;
  categoryLabel: string;
  roleTitle: string;
  quantity: number;
  primary: EquipmentSpec;
  alternative: EquipmentSpec | null;
  sizingBasis: string;
  normativeRef: string;
  status: 'ok' | 'warning' | 'alert';
  notes: string[];
}

export interface EquipmentSizingRequest {
  conditionedAreaM2: number;
  bedroomCount: number;
  bathroomCount: number;
  totalHeatingDemandKw: number;
  totalCoolingDemandKw: number;
  radiantHeatingKw: number;
  radiantCoolingKw: number;
  coolingDeficitKw: number;
  totalCircuitFlowLMin: number;
  maxCircuitPressureDropKpa: number;
  summerSupplyWaterC: number;
  dewPointC: number;
}

export interface EquipmentSizingResult {
  detectedBedrooms: number;
  estimatedOccupants: number;
  dhwDailyDemandLiters60C: number;
  coolingDeficitKw: number;
  totalHydraulicFlowM3h: number;
  requiredPumpHeadM: number;
  catalogSize: number;
  llmTokensUsed: number;
  recommendations: EquipmentRecommendation[];
}
