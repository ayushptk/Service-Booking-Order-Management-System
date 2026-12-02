"""Tests for application startup, API versioning, routing, and error handling."""

from fastapi.testclient import TestClient

from app.api.deps import PaginationDep
from app.core.exceptions import NotFoundError
from app.main import app

client = TestClient(app)


def test_read_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["api_v1"] == "/api/v1"
    assert data["docs"] == "/docs"
    assert data["health"] == "/api/v1/health"


def test_root_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_v1_health_check() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["environment"] == "development"


def test_openapi_schema_served_under_v1() -> None:
    response = client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "/api/v1/health" in schema["paths"]


def test_consistent_404_error_envelope() -> None:
    response = client.get("/api/v1/non-existent-endpoint")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "HTTP_404"
    assert "message" in body["error"]


def test_app_exception_and_pagination_dependency() -> None:
    @app.get("/_test/error")
    def _raise_not_found() -> None:
        raise NotFoundError("Sample item missing")

    @app.get("/_test/pagination")
    def _echo_pagination(pagination: PaginationDep) -> dict[str, int]:
        return {"limit": pagination.limit, "offset": pagination.offset}

    try:
        err_resp = client.get("/_test/error")
        assert err_resp.status_code == 404
        assert err_resp.json() == {
            "error": {
                "code": "NOT_FOUND",
                "message": "Sample item missing",
                "details": None,
            }
        }

        ok_resp = client.get("/_test/pagination?limit=10&offset=5")
        assert ok_resp.status_code == 200
        assert ok_resp.json() == {"limit": 10, "offset": 5}

        invalid_resp = client.get("/_test/pagination?limit=500")
        assert invalid_resp.status_code == 422
        assert invalid_resp.json()["error"]["code"] == "VALIDATION_ERROR"
    finally:
        app.router.routes = [
            route for route in app.router.routes if not getattr(route, "path", "").startswith("/_test/")
        ]
