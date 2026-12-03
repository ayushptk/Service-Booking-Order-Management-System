"""Central error-envelope and HTTP status contract tests."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import (
    BookingConflictError,
    InvalidBookingTransitionError,
    PermissionDeniedError,
    ResourceNotFoundError,
    register_exception_handlers,
)


def test_domain_exceptions_use_consistent_status_and_envelope() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/bad")
    def bad() -> None:
        raise InvalidBookingTransitionError("invalid transition")

    @app.get("/forbidden")
    def forbidden() -> None:
        raise PermissionDeniedError("denied")

    @app.get("/missing")
    def missing() -> None:
        raise ResourceNotFoundError("missing")

    @app.get("/conflict")
    def conflict() -> None:
        raise BookingConflictError("conflict")

    client = TestClient(app, raise_server_exceptions=False)
    for path, expected in (("/bad", 400), ("/forbidden", 403), ("/missing", 404), ("/conflict", 409)):
        response = client.get(path)
        assert response.status_code == expected
        assert set(response.json()["error"]) == {"code", "message", "details"}


def test_validation_not_found_and_internal_errors_are_sanitized() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/typed")
    def typed(value: int) -> dict[str, int]:
        return {"value": value}

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("internal-password-or-stack-detail")

    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/typed?value=bad").status_code == 422
    assert client.get("/absent").status_code == 404
    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["message"] == "An unexpected internal error occurred"
    assert "internal-password" not in response.text
