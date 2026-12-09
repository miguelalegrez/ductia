"""Integration smoke tests for the FastAPI application."""

from fastapi.testclient import TestClient

from ductia.main import create_app


def test_health_endpoint_returns_ok() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "ductia",
        "version": "0.1.0",
    }
