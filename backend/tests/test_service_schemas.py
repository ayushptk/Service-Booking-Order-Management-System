"""Service catalog input validation tests."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.service import ServiceCreate, ServiceUpdate


def test_service_create_accepts_valid_fixed_point_catalog_data() -> None:
    service = ServiceCreate(
        name="  Standard Cleaning  ",
        slug="standard-cleaning",
        price=Decimal("49.99"),
        duration_minutes=60,
    )
    assert service.name == "Standard Cleaning"
    assert service.price == Decimal("49.99")


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "A", "slug": "ok", "price": "1.00", "duration_minutes": 1},
        {"name": "Valid", "slug": "Not Valid", "price": "1.00", "duration_minutes": 1},
        {"name": "Valid", "slug": "valid", "price": "-0.01", "duration_minutes": 1},
        {"name": "Valid", "slug": "valid", "price": "1.00", "duration_minutes": 0},
        {"name": "Valid", "slug": "valid", "price": "1.001", "duration_minutes": 60},
    ],
)
def test_service_create_rejects_invalid_catalog_values(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ServiceCreate(**payload)


def test_service_update_requires_change_and_validates_optional_values() -> None:
    with pytest.raises(ValidationError, match="at least one field"):
        ServiceUpdate()
    with pytest.raises(ValidationError):
        ServiceUpdate(duration_minutes=1441)
    assert ServiceUpdate(name="  Updated  ").name == "Updated"
