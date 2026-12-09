"""FastAPI inbound REST adapter wiring CAD inspection and radiant ceiling design."""

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import ezdxf
from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from ductia.modules.cad.adapters.outbound.cad.ezdxf_reader import EzdxfFloorPlanReader
from ductia.modules.cad.adapters.outbound.cad.ezdxf_writer import EzdxfFloorPlanWriter
from ductia.modules.cad.adapters.outbound.cad.svg_renderer import SvgFloorPlanRenderer
from ductia.modules.cad.application.inspect_floor_plan import InspectFloorPlan
from ductia.modules.cad.domain import (
    CadOverlay,
    CadUnits,
    DxfSecurityLimits,
    FloorPlan,
    LayerMapping,
)
from ductia.modules.radiant.adapters.outbound.geometry.shapely_panel_solver import (
    ShapelyColumnPanelSolver,
)
from ductia.modules.radiant.application import (
    DesignRadiantCeiling,
    build_cad_overlay,
    default_excluded_room_ids,
    is_bathroom_room,
)
from ductia.modules.radiant.domain import (
    CteClimateZone,
    ProjectFacts,
    RadiantDesignResult,
)
from ductia.shared.config import get_settings
from ductia.shared.errors import CadReadError, CadValidationError

_SAFE_STEM_RE = re.compile(r"[^A-Za-z0-9_-]+")


# ---------- Boundary Pydantic DTOs (never leak into domain/) ----------


class LayerSummaryDTO(BaseModel):
    name: str
    entity_count: int
    entity_types: list[str]
    suggested_role: str
    is_xref: bool


class RoomInspectDTO(BaseModel):
    id: str
    name: str
    layer: str
    area_m2: float
    perimeter_m: float
    is_bathroom: bool
    included_by_default: bool


class PlanInspectResponse(BaseModel):
    plan_id: str
    source_name: str
    dxf_version: str
    declared_units: str
    effective_units: str
    is_scale_confirmed: bool
    is_utm_georeferenced: bool
    total_entities: int
    total_area_m2: float
    room_count: int
    xref_layers: list[str]
    layers: list[LayerSummaryDTO]
    rooms: list[RoomInspectDTO]
    warnings: list[str]
    preview_url: str


class LayerMappingRequest(BaseModel):
    wall_layers: list[str] = Field(default_factory=list)
    room_layers: list[str] = Field(default_factory=list)
    text_layers: list[str] = Field(default_factory=list)
    window_layers: list[str] = Field(default_factory=list)
    luminaire_layers: list[str] = Field(default_factory=list)
    furniture_layers: list[str] = Field(default_factory=list)


class ProjectFactsRequest(BaseModel):
    climate_zone: CteClimateZone = CteClimateZone.C
    winter_supply_c: float = 40.0
    winter_return_c: float = 37.0
    winter_ambient_c: float = 22.0
    summer_supply_c: float = 13.0
    summer_return_c: float = 15.0
    summer_ambient_c: float = 23.0
    summer_rh_pct: float = 50.0
    connection_gap_m: float = Field(default=0.15, ge=0.15, le=0.30)
    window_margin_m: float = Field(default=0.20, ge=0.0, le=0.50)
    min_active_ratio: float = Field(default=0.55, ge=0.30, le=0.90)
    max_active_ratio: float = Field(default=0.70, ge=0.35, le=0.95)
    use_600_for_bathrooms: bool = True
    bathrooms_heating_only: bool = True
    excluded_room_ids: list[str] = Field(default_factory=list)


class DesignRequest(BaseModel):
    units_override: CadUnits | None = None
    layer_mapping: LayerMappingRequest | None = None
    project_facts: ProjectFactsRequest = Field(default_factory=ProjectFactsRequest)


class CircuitDTO(BaseModel):
    circuit_number: int
    room_id: str
    room_name: str
    panel_count: int
    active_area_m2: float
    design_flow_l_min: float
    pressure_drop_pa: float


class RoomDesignDTO(BaseModel):
    room_id: str
    room_name: str
    room_area_m2: float
    is_bathroom: bool
    included: bool
    active_area_m2: float
    active_ratio_pct: float
    panel_count: int
    panel_counts_by_type: dict[str, int]
    circuit_numbers: list[int]
    heating_power_w: float
    cooling_power_w: float
    estimated_heating_load_w: float
    estimated_cooling_load_w: float
    heating_deficit_w: float
    cooling_deficit_w: float
    notes: list[str]


class NormativeCheckDTO(BaseModel):
    code: str
    title: str
    status: str
    reference: str
    detail: str


class DesignSummaryDTO(BaseModel):
    total_conditioned_area_m2: float
    total_active_area_m2: float
    global_active_ratio_pct: float
    total_panels: int
    total_circuits: int
    total_heating_w: float
    total_cooling_w: float
    total_estimated_heating_load_w: float
    total_estimated_cooling_load_w: float
    dew_point_c: float
    revision_markers_count: int
    llm_tokens_used: int = 0


class RadiantDesignResponse(BaseModel):
    plan_id: str
    source_name: str
    effective_units: str
    summary: DesignSummaryDTO
    rooms: list[RoomDesignDTO]
    circuits: list[CircuitDTO]
    normative_checks: list[NormativeCheckDTO]
    warnings: list[str]
    preview_url: str
    export_dxf_url: str


# ---------- Safe UUID-keyed Beta session store ----------


@dataclass
class PlanSession:
    """In-memory Beta workspace state referencing a UUID-named DXF file on disk."""

    plan_id: str
    source_name: str
    dxf_path: Path
    floor_plan: FloorPlan
    design: RadiantDesignResult | None = None
    overlay: CadOverlay | None = None


# NOTE(learning-es): Almacén temporal seguro para la Beta v0.1. Cada plano subido se guarda
# bajo una clave UUID (nunca con el nombre de archivo del usuario para evitar path traversal).
# En Fase 3 se cambia por PostgreSQL + S3 detrás de un puerto sin tocar el dominio.
class BetaPlanService:
    """Orchestrates CAD inspection, radiant design, SVG preview, and DXF export for Beta API."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        settings = get_settings()
        self._limits = DxfSecurityLimits(
            max_file_size_bytes=settings.max_dxf_size_bytes,
            max_entity_count=settings.max_dxf_entities,
        )
        self._storage_dir = storage_dir or Path(tempfile.mkdtemp(prefix="ductia_plans_"))
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        self._inspect = InspectFloorPlan(EzdxfFloorPlanReader(), self._limits)
        self._designer = DesignRadiantCeiling(ShapelyColumnPanelSolver())
        self._writer = EzdxfFloorPlanWriter()
        self._renderer = SvgFloorPlanRenderer()
        self._sessions: dict[str, PlanSession] = {}

    def ingest_bytes(self, filename: str, raw_bytes: bytes) -> PlanSession:
        """Validate security limits, persist under UUID filename, and inspect the DXF."""
        if not filename.lower().endswith(".dxf"):
            raise CadValidationError("Only '.dxf' files are supported in Beta v0.1.")
        self._limits.validate_file_size(len(raw_bytes))

        plan_id = uuid4().hex[:12]
        safe_path = self._storage_dir / f"{plan_id}.dxf"
        safe_path.write_bytes(raw_bytes)

        try:
            floor_plan = self._inspect.execute(safe_path)
        except Exception:
            safe_path.unlink(missing_ok=True)
            raise

        session = PlanSession(
            plan_id=plan_id,
            source_name=Path(filename).name,
            dxf_path=safe_path,
            floor_plan=floor_plan,
        )
        self._sessions[plan_id] = session
        return session

    def load_demo_sample(self) -> PlanSession:
        """Load local sample DXF if available, or synthesize a realistic 4-room apartment DXF."""
        for candidate in (
            Path("samples/floor-plan-apartment.dxf"),
            Path("../../samples/floor-plan-apartment.dxf"),
        ):
            if candidate.exists() and candidate.is_file():
                return self.ingest_bytes(candidate.name, candidate.read_bytes())
        return self.ingest_bytes("demo-apartment.dxf", self._build_synthetic_demo_dxf())

    def get_session(self, plan_id: str) -> PlanSession:
        session = self._sessions.get(plan_id)
        if session is None:
            raise KeyError(plan_id)
        return session

    def run_design(self, plan_id: str, request: DesignRequest) -> PlanSession:
        """Optionally re-parse with user layer/unit overrides and compute radiant ceiling design."""
        session = self.get_session(plan_id)

        layer_mapping: LayerMapping | None = None
        if request.layer_mapping is not None:
            lm = request.layer_mapping
            layer_mapping = LayerMapping(
                wall_layers=frozenset(lm.wall_layers),
                room_layers=frozenset(lm.room_layers),
                text_layers=frozenset(lm.text_layers),
                window_layers=frozenset(lm.window_layers),
                luminaire_layers=frozenset(lm.luminaire_layers),
                furniture_layers=frozenset(lm.furniture_layers),
            )

        if request.units_override is not None or layer_mapping is not None:
            session.floor_plan = self._inspect.execute(
                session.dxf_path,
                units_override=request.units_override,
                layer_mapping=layer_mapping,
            )

        pf = request.project_facts
        facts = ProjectFacts(
            climate_zone=pf.climate_zone,
            winter_supply_c=pf.winter_supply_c,
            winter_return_c=pf.winter_return_c,
            winter_ambient_c=pf.winter_ambient_c,
            summer_supply_c=pf.summer_supply_c,
            summer_return_c=pf.summer_return_c,
            summer_ambient_c=pf.summer_ambient_c,
            summer_rh_pct=pf.summer_rh_pct,
            connection_gap_m=pf.connection_gap_m,
            window_margin_m=pf.window_margin_m,
            min_active_ratio=pf.min_active_ratio,
            max_active_ratio=pf.max_active_ratio,
            use_600_for_bathrooms=pf.use_600_for_bathrooms,
            bathrooms_heating_only=pf.bathrooms_heating_only,
            excluded_room_ids=frozenset(pf.excluded_room_ids),
        )

        design = self._designer.execute(session.floor_plan, facts)
        overlay = build_cad_overlay(design, session.floor_plan)
        session.design = design
        session.overlay = overlay
        return session

    def render_preview_svg(self, plan_id: str) -> str:
        session = self.get_session(plan_id)
        return self._renderer.render_svg(session.floor_plan, session.overlay)

    def export_dxf(self, plan_id: str) -> tuple[str, bytes]:
        session = self.get_session(plan_id)
        if session.overlay is None:
            raise CadValidationError("Run radiant ceiling design before exporting DXF.")
        dxf_bytes = self._writer.export_overlay_bytes(
            session.overlay,
            target_units=session.floor_plan.effective_units,
        )
        clean_stem = _SAFE_STEM_RE.sub("_", Path(session.source_name).stem).strip("_") or "plan"
        return f"DUCTIA_{clean_stem}.dxf", dxf_bytes

    @staticmethod
    def _build_synthetic_demo_dxf() -> bytes:
        """Generate a clean 4-room apartment DXF in meters when no local sample file exists."""
        import io

        doc = ezdxf.new("R2010")
        doc.header["$INSUNITS"] = 6
        msp = doc.modelspace()
        doc.layers.add("A-ROOM", color=7)
        doc.layers.add("A-ANNO", color=3)
        doc.layers.add("A-GLAZ", color=4)

        rooms = [
            ("SALON-COMEDOR", (0.0, 0.0, 6.5, 5.2)),
            ("COCINA", (6.5, 0.0, 10.5, 5.2)),
            ("DORMITORIO 1", (0.0, 5.2, 4.6, 8.8)),
            ("BANO 1", (4.6, 5.2, 7.2, 8.8)),
            ("DORMITORIO 2", (7.2, 5.2, 10.5, 8.8)),
        ]
        for name, (x0, y0, x1, y1) in rooms:
            msp.add_lwpolyline(
                [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
                close=True,
                dxfattribs={"layer": "A-ROOM"},
            )
            msp.add_text(
                name,
                height=0.25,
                dxfattribs={"layer": "A-ANNO", "insert": ((x0 + x1) / 2, (y0 + y1) / 2)},
            )
        msp.add_line((1.0, 0.0), (4.0, 0.0), dxfattribs={"layer": "A-GLAZ"})
        msp.add_line((1.0, 8.8), (3.5, 8.8), dxfattribs={"layer": "A-GLAZ"})

        buf = io.StringIO()
        doc.write(buf)
        return buf.getvalue().encode("utf-8")


def _to_inspect_response(session: PlanSession) -> PlanInspectResponse:
    fp = session.floor_plan
    excluded_defaults = default_excluded_room_ids(fp)
    return PlanInspectResponse(
        plan_id=session.plan_id,
        source_name=session.source_name,
        dxf_version=fp.dxf_version,
        declared_units=fp.declared_units.value,
        effective_units=fp.effective_units.value,
        is_scale_confirmed=fp.is_scale_confirmed,
        is_utm_georeferenced=fp.is_utm_georeferenced,
        total_entities=fp.total_entities,
        total_area_m2=fp.total_area_m2,
        room_count=fp.room_count,
        xref_layers=list(fp.xref_layers),
        layers=[
            LayerSummaryDTO(
                name=layer.name,
                entity_count=layer.entity_count,
                entity_types=sorted(layer.entity_types),
                suggested_role=layer.suggested_role.value,
                is_xref=layer.is_xref,
            )
            for layer in fp.layers
        ],
        rooms=[
            RoomInspectDTO(
                id=room.id,
                name=room.name,
                layer=room.layer,
                area_m2=room.area_m2,
                perimeter_m=room.perimeter_m,
                is_bathroom=is_bathroom_room(room.name),
                included_by_default=room.id not in excluded_defaults,
            )
            for room in fp.rooms
        ],
        warnings=list(fp.warnings),
        preview_url=f"/api/v1/plans/{session.plan_id}/preview.svg",
    )


def _to_design_response(session: PlanSession) -> RadiantDesignResponse:
    assert session.design is not None
    d = session.design
    return RadiantDesignResponse(
        plan_id=session.plan_id,
        source_name=session.source_name,
        effective_units=session.floor_plan.effective_units.value,
        summary=DesignSummaryDTO(
            total_conditioned_area_m2=d.total_conditioned_area_m2,
            total_active_area_m2=d.total_active_area_m2,
            global_active_ratio_pct=d.global_active_ratio_pct,
            total_panels=d.total_panels,
            total_circuits=len(d.circuits),
            total_heating_w=d.total_heating_w,
            total_cooling_w=d.total_cooling_w,
            total_estimated_heating_load_w=d.total_estimated_heating_load_w,
            total_estimated_cooling_load_w=d.total_estimated_cooling_load_w,
            dew_point_c=d.dew_point_c,
            revision_markers_count=len(d.revision_markers),
            llm_tokens_used=0,
        ),
        rooms=[
            RoomDesignDTO(
                room_id=r.room_id,
                room_name=r.room_name,
                room_area_m2=r.room_area_m2,
                is_bathroom=r.is_bathroom,
                included=r.included,
                active_area_m2=r.active_area_m2,
                active_ratio_pct=r.active_ratio_pct,
                panel_count=len(r.panels),
                panel_counts_by_type=r.panel_counts_by_type,
                circuit_numbers=[c.circuit_number for c in r.circuits],
                heating_power_w=r.heating_power_w,
                cooling_power_w=r.cooling_power_w,
                estimated_heating_load_w=r.estimated_heating_load_w,
                estimated_cooling_load_w=r.estimated_cooling_load_w,
                heating_deficit_w=r.heating_deficit_w,
                cooling_deficit_w=r.cooling_deficit_w,
                notes=list(r.notes),
            )
            for r in d.rooms
        ],
        circuits=[
            CircuitDTO(
                circuit_number=c.circuit_number,
                room_id=c.room_id,
                room_name=c.room_name,
                panel_count=c.panel_count,
                active_area_m2=c.active_area_m2,
                design_flow_l_min=c.design_flow_l_min,
                pressure_drop_pa=c.pressure_drop_pa,
            )
            for c in d.circuits
        ],
        normative_checks=[
            NormativeCheckDTO(
                code=nc.code,
                title=nc.title,
                status=nc.status.value,
                reference=nc.reference,
                detail=nc.detail,
            )
            for nc in d.normative_checks
        ],
        warnings=list(d.warnings),
        preview_url=f"/api/v1/plans/{session.plan_id}/preview.svg",
        export_dxf_url=f"/api/v1/plans/{session.plan_id}/export.dxf",
    )


def create_plans_router(service: BetaPlanService) -> APIRouter:
    """Create the /api/v1/plans FastAPI router bound to a BetaPlanService instance."""
    router = APIRouter(prefix="/api/v1/plans", tags=["plans"])

    @router.post("/upload", response_model=PlanInspectResponse)
    async def upload_dxf(file: UploadFile = File(...)) -> PlanInspectResponse:  # noqa: B008
        filename = file.filename or "upload.dxf"
        raw_bytes = await file.read()
        try:
            session = service.ingest_bytes(filename, raw_bytes)
        except CadValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except CadReadError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _to_inspect_response(session)

    @router.post("/load-sample", response_model=PlanInspectResponse)
    def load_sample_dxf() -> PlanInspectResponse:
        try:
            session = service.load_demo_sample()
        except (CadValidationError, CadReadError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _to_inspect_response(session)

    @router.post("/{plan_id}/design", response_model=RadiantDesignResponse)
    def design_radiant_ceiling(plan_id: str, payload: DesignRequest) -> RadiantDesignResponse:
        try:
            session = service.run_design(plan_id, payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.") from exc
        except (CadValidationError, CadReadError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return _to_design_response(session)

    @router.get("/{plan_id}/preview.svg")
    def get_preview_svg(plan_id: str) -> Response:
        try:
            svg_markup = service.render_preview_svg(plan_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.") from exc
        return Response(
            content=svg_markup.encode("utf-8"),
            media_type="image/svg+xml; charset=utf-8",
        )

    @router.get("/{plan_id}/export.dxf")
    def export_dxf(plan_id: str) -> Response:
        try:
            download_name, dxf_bytes = service.export_dxf(plan_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.") from exc
        except CadValidationError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return Response(
            content=dxf_bytes,
            media_type="application/dxf",
            headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
        )

    return router
