"""End-to-end integration tests for the Ductia Beta REST API and Web UI."""

import io
from pathlib import Path

import ezdxf
from fastapi.testclient import TestClient

from ductia.api.plans_router import BetaPlanService
from ductia.main import create_app


def _synthetic_apartment_bytes() -> bytes:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6
    msp = doc.modelspace()
    doc.layers.add("A-ROOM")
    doc.layers.add("A-ANNO")
    doc.layers.add("A-GLAZ")

    rooms = [
        ("SALON", (0.0, 0.0, 6.0, 5.0)),
        ("COCINA", (6.0, 0.0, 10.0, 5.0)),
        ("BANO 1", (0.0, 5.0, 3.0, 7.5)),
        ("GARAJE", (3.0, 5.0, 10.0, 7.5)),
    ]
    for name, (x0, y0, x1, y1) in rooms:
        msp.add_lwpolyline(
            [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
            close=True,
            dxfattribs={"layer": "A-ROOM"},
        )
        msp.add_text(
            name,
            height=0.2,
            dxfattribs={"layer": "A-ANNO", "insert": ((x0 + x1) / 2, (y0 + y1) / 2)},
        )
    msp.add_line((1.0, 0.0), (4.0, 0.0), dxfattribs={"layer": "A-GLAZ"})
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


def test_full_beta_workflow_upload_design_preview_and_export(tmp_path: Path) -> None:
    app = create_app(plan_service=BetaPlanService(storage_dir=tmp_path))
    client = TestClient(app)

    # 1. Web UI served cleanly at /
    ui_res = client.get("/")
    assert ui_res.status_code == 200
    assert "Ductia" in ui_res.text

    # 2. Upload synthetic DXF
    upload_res = client.post(
        "/api/v1/plans/upload",
        files={"file": ("vivienda.dxf", _synthetic_apartment_bytes(), "application/dxf")},
    )
    assert upload_res.status_code == 200
    inspect = upload_res.json()
    plan_id = inspect["plan_id"]
    assert inspect["room_count"] == 4

    # Garaje should be auto-excluded by default, Bano 1 tagged as bathroom
    rooms_by_name = {r["name"]: r for r in inspect["rooms"]}
    assert rooms_by_name["GARAJE"]["included_by_default"] is False
    assert rooms_by_name["BANO 1"]["is_bathroom"] is True

    # 3. Run deterministic radiant ceiling design (0 LLM tokens)
    design_res = client.post(
        f"/api/v1/plans/{plan_id}/design",
        json={
            "units_override": "m",
            "project_facts": {
                "climate_zone": "C",
                "excluded_room_ids": [rooms_by_name["GARAJE"]["id"]],
            },
        },
    )
    assert design_res.status_code == 200
    design = design_res.json()
    summary = design["summary"]
    assert summary["llm_tokens_used"] == 0
    assert summary["total_panels"] > 0
    assert summary["total_circuits"] >= 3
    assert all(c["active_area_m2"] <= 12.0 for c in design["circuits"])
    assert any(nc["code"] == "RITE-CONDENSATION" for nc in design["normative_checks"])

    # 4. Fetch overlaid vector SVG preview
    svg_res = client.get(f"/api/v1/plans/{plan_id}/preview.svg")
    assert svg_res.status_code == 200
    assert svg_res.headers["content-type"].startswith("image/svg+xml")
    assert 'data-layer="panels"' in svg_res.text

    # 5. Export clean DUCTIA_*.dxf and verify ezdxf can parse it cleanly
    dxf_res = client.get(f"/api/v1/plans/{plan_id}/export.dxf")
    assert dxf_res.status_code == 200
    assert "DUCTIA_vivienda.dxf" in dxf_res.headers["content-disposition"]
    exported_doc = ezdxf.read(io.StringIO(dxf_res.content.decode("utf-8")))
    assert len(exported_doc.modelspace()) > 0
    assert "DUCTIA_TEXTS" in exported_doc.layers


def test_upload_rejects_non_dxf_file(tmp_path: Path) -> None:
    app = create_app(plan_service=BetaPlanService(storage_dir=tmp_path))
    client = TestClient(app)

    res = client.post(
        "/api/v1/plans/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert res.status_code == 422
