"""Pure CAD domain models and security limits (Python stdlib only)."""

from dataclasses import dataclass
from enum import StrEnum

from ductia.shared.errors import CadValidationError


# NOTE(learning-es): StrEnum (Python 3.11+) es el equivalente a un enum de Java que
# además se comporta como str nativo (ideal para serializar a JSON sin boilerplate).
# Aquí modelamos las unidades de dibujo que declara el header $INSUNITS de un archivo DXF.
class CadUnits(StrEnum):
    """Supported CAD drawing units mapped from DXF $INSUNITS."""

    MILLIMETERS = "mm"
    CENTIMETERS = "cm"
    METERS = "m"
    UNITLESS = "unitless"
    OTHER = "other"

    @classmethod
    def from_insunits(cls, code: int | None) -> "CadUnits":
        """Map a DXF header $INSUNITS integer code into a CadUnits enum value."""
        if code is None or code == 0:
            return cls.UNITLESS
        mapping = {
            4: cls.MILLIMETERS,
            5: cls.CENTIMETERS,
            6: cls.METERS,
        }
        return mapping.get(code, cls.OTHER)

    @property
    def to_meters_factor(self) -> float | None:
        """Return the multiplier to convert linear drawing units into meters."""
        factors: dict[CadUnits, float | None] = {
            CadUnits.MILLIMETERS: 0.001,
            CadUnits.CENTIMETERS: 0.01,
            CadUnits.METERS: 1.0,
            CadUnits.UNITLESS: None,
            CadUnits.OTHER: None,
        }
        return factors[self]


# NOTE(learning-es): Rol semántico asignado a cada capa CAD. En planos reales españoles
# las capas tienen nombres muy variados (ej. A-WALL, 3_03c, 0_aux_sup_util, PLUZ_1).
# El lector propone un rol heurístico (0 tokens) y el usuario lo confirma en Project Facts.
class LayerRole(StrEnum):
    """Semantic architectural role inferred or confirmed for a DXF layer."""

    WALL = "wall"
    ROOM_POLYLINE = "room_polyline"
    TEXT = "text"
    WINDOW = "window"
    DOOR = "door"
    LUMINAIRE = "luminaire"
    FURNITURE = "furniture"
    DIMENSION = "dimension"
    XREF = "xref"
    OTHER = "other"


@dataclass(frozen=True)
class Point2D:
    """Immutable 2D Cartesian coordinate (pure Python stdlib)."""

    x: float
    y: float


@dataclass(frozen=True)
class Segment2D:
    """Immutable 2D line segment belonging to a CAD layer."""

    start: Point2D
    end: Point2D
    layer: str


# NOTE(learning-es): Value Object inmutable (frozen=True, equivalente a un `record` en Java).
# Representa el rectángulo envolvente (bounding box) del plano en unidades del dibujo.
# Al ser inmutable, si pasa __post_init__ garantizamos que nunca existe un BoundingBox inválido.
@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned 2D bounding box in drawing coordinates."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def __post_init__(self) -> None:
        if self.max_x < self.min_x:
            raise CadValidationError(
                f"BoundingBox max_x ({self.max_x}) must be >= min_x ({self.min_x})."
            )
        if self.max_y < self.min_y:
            raise CadValidationError(
                f"BoundingBox max_y ({self.max_y}) must be >= min_y ({self.min_y})."
            )

    @property
    def width(self) -> float:
        """Return bounding box span along the X axis."""
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        """Return bounding box span along the Y axis."""
        return self.max_y - self.min_y


# NOTE(learning-es): Resumen inmutable de una capa CAD (ej. A-WALL, A-FURN, A-ANNO).
# Usamos frozenset en lugar de set para mantener la inmutabilidad real del Value Object.
@dataclass(frozen=True)
class LayerSummary:
    """Summary of entities found inside a single DXF layer."""

    name: str
    entity_count: int
    entity_types: frozenset[str]
    suggested_role: LayerRole = LayerRole.OTHER
    is_xref: bool = False

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise CadValidationError("Layer name must not be empty.")
        if self.entity_count < 0:
            raise CadValidationError("Layer entity_count must be >= 0.")


# NOTE(learning-es): Mapeo explícito de capas que puede confirmar o editar el usuario en la UI
# cuando el nombre de capa del plano es ambiguo (ej. `3_03c` para muros en catalán).
@dataclass(frozen=True)
class LayerMapping:
    """User-confirmed mapping from DXF layer names to semantic roles."""

    wall_layers: frozenset[str] = frozenset()
    room_layers: frozenset[str] = frozenset()
    text_layers: frozenset[str] = frozenset()
    window_layers: frozenset[str] = frozenset()
    luminaire_layers: frozenset[str] = frozenset()
    furniture_layers: frozenset[str] = frozenset()


# NOTE(learning-es): Entidad/VO central de dominio: una estancia cerrada detectada en el plano.
# Fíjate en que aquí NO hay ningún objeto de ezdxf ni shapely: solo tipos puros de Python.
# Las áreas, perímetros y polígonos siempre se expresan en metros / m² para el motor RITE/CTE.
@dataclass(frozen=True)
class Room:
    """An enclosed architectural space extracted from a floor plan."""

    id: str
    name: str
    layer: str
    area_m2: float
    perimeter_m: float
    vertices_count: int
    labels: tuple[str, ...] = ()
    polygon_m: tuple[Point2D, ...] = ()
    centroid_m: Point2D | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise CadValidationError("Room id must not be empty.")
        if not self.name.strip():
            raise CadValidationError("Room name must not be empty.")
        if self.area_m2 <= 0:
            raise CadValidationError(f"Room '{self.name}' area_m2 must be > 0.")
        if self.perimeter_m <= 0:
            raise CadValidationError(f"Room '{self.name}' perimeter_m must be > 0.")
        if self.vertices_count < 3:
            raise CadValidationError(f"Room '{self.name}' vertices_count must be >= 3.")


# NOTE(learning-es): Agregado raíz del módulo `cad`. Agrupa toda la información determinista
# extraída de un .dxf (metadatos, capas, estancias, textos y avisos para Project Facts).
# Guardamos tanto declared_units ($INSUNITS del archivo) como effective_units (la unidad real
# aplicada) porque en CAD real los encabezados a menudo contradicen la escala del dibujo.
@dataclass(frozen=True)
class FloorPlan:
    """Aggregated deterministic representation of an inspected CAD floor plan."""

    source_name: str
    dxf_version: str
    declared_units: CadUnits
    effective_units: CadUnits
    total_entities: int
    layers: tuple[LayerSummary, ...]
    rooms: tuple[Room, ...]
    texts: tuple[str, ...]
    bounding_box: BoundingBox | None
    warnings: tuple[str, ...] = ()
    xref_layers: tuple[str, ...] = ()
    is_utm_georeferenced: bool = False
    base_segments_m: tuple[Segment2D, ...] = ()
    window_segments_m: tuple[Segment2D, ...] = ()
    luminaire_points_m: tuple[Point2D, ...] = ()

    @property
    def room_count(self) -> int:
        """Return the number of detected rooms."""
        return len(self.rooms)

    @property
    def total_area_m2(self) -> float:
        """Return total net interior area across all detected rooms, rounded to 2 decimals."""
        return round(sum(room.area_m2 for room in self.rooms), 2)

    @property
    def is_scale_confirmed(self) -> bool:
        """Return True only when effective units are known and match declared units."""
        return (
            self.effective_units.to_meters_factor is not None
            and self.declared_units == self.effective_units
        )


# NOTE(learning-es): Política de seguridad defensiva del dominio CAD (ADR-0001).
# Evita ataques DoS por archivos gigantes o explosión de entidades antes de lanzar
# operaciones pesadas con ezdxf/shapely. Vive en domain/ porque es una regla de negocio
# independiente de cómo se lean los archivos.
@dataclass(frozen=True)
class DxfSecurityLimits:
    """Hard security limits enforced before and during DXF ingestion."""

    max_file_size_bytes: int = 25 * 1024 * 1024
    max_entity_count: int = 200_000

    def __post_init__(self) -> None:
        if self.max_file_size_bytes <= 0:
            raise CadValidationError("max_file_size_bytes must be > 0.")
        if self.max_entity_count <= 0:
            raise CadValidationError("max_entity_count must be > 0.")

    def validate_file_size(self, size_bytes: int) -> None:
        """Validate that an incoming DXF file is non-empty and within the byte limit."""
        if size_bytes <= 0:
            raise CadValidationError("DXF file is empty.")
        if size_bytes > self.max_file_size_bytes:
            raise CadValidationError(
                f"DXF file size ({size_bytes} bytes) exceeds limit "
                f"({self.max_file_size_bytes} bytes)."
            )

    def validate_entity_count(self, entity_count: int) -> None:
        """Validate that modelspace entity count is non-negative and within the limit."""
        if entity_count < 0:
            raise CadValidationError("DXF entity count cannot be negative.")
        if entity_count > self.max_entity_count:
            raise CadValidationError(
                f"DXF entity count ({entity_count}) exceeds limit ({self.max_entity_count})."
            )
