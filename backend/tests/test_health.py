from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.routes import health
from app.main import app

client = TestClient(app)


def test_liveness_does_not_depend_on_database() -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_frontend_origin_is_allowed_for_api_requests() -> None:
    response = client.options(
        "/api/v1/projects",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_unconfigured_origin_is_not_allowed() -> None:
    response = client.options(
        "/api/v1/projects",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_readiness_reports_database_available(monkeypatch) -> None:
    monkeypatch.setattr(health, "check_database", lambda: None)

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_readiness_returns_service_unavailable_when_database_fails(monkeypatch) -> None:
    def fail_database_check() -> None:
        raise SQLAlchemyError("connection failed")

    monkeypatch.setattr(health, "check_database", fail_database_check)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "database_unavailable"}
