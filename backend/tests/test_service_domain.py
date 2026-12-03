"""Service management domain behavior tests without an external database."""

from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.exceptions import NotFoundError
from app.models.service import Service
from app.schemas.service import ServiceUpdate
from app.services.service import deactivate_service, get_active_service, update_service


class FakeServiceSession:
    def __init__(self, service: Service | None) -> None:
        self.service = service
        self.commits = 0

    def get(self, _model, _service_id):  # type: ignore[no-untyped-def]
        return self.service

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, _service) -> None:  # type: ignore[no-untyped-def]
        pass


def make_service(active: bool = True) -> Service:
    return Service(
        id=uuid4(),
        name="Standard Cleaning",
        slug="standard-cleaning",
        price=Decimal("49.99"),
        duration_minutes=60,
        is_active=active,
    )


def test_missing_and_inactive_services_are_not_publicly_retrievable() -> None:
    with pytest.raises(NotFoundError):
        get_active_service(FakeServiceSession(None), uuid4())  # type: ignore[arg-type]
    with pytest.raises(NotFoundError):
        get_active_service(FakeServiceSession(make_service(active=False)), uuid4())  # type: ignore[arg-type]


def test_admin_update_and_soft_deactivation_preserve_the_service_row() -> None:
    service = make_service()
    db = FakeServiceSession(service)

    updated = update_service(db, service, ServiceUpdate(price=Decimal("54.99"), duration_minutes=75))  # type: ignore[arg-type]
    assert updated.price == Decimal("54.99")
    assert updated.duration_minutes == 75
    assert updated.is_active is True
    assert deactivate_service(db, service) is service  # type: ignore[arg-type]
    assert service.is_active is False
    assert db.commits == 2
