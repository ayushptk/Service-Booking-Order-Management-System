"""Regression tests for assessment audit findings."""
from uuid import uuid4
import pytest
from pydantic import ValidationError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.schemas.auth import RegistrationRequest
from app.schemas.service import ServiceUpdate, ServiceCreate
from app.core.exceptions import register_exception_handlers, ForbiddenError
from app.api.v1.routes.bookings import booking_details
from app.models import Booking, User, UserRole


def test_validation_never_echoes_password():
    app = FastAPI()
    register_exception_handlers(app)
    @app.post('/register')
    def register(payload: RegistrationRequest):
        return {}
    response = TestClient(app).post('/register', json={'password': 'secret'})
    assert response.status_code == 422
    assert 'secret' not in response.text


@pytest.mark.parametrize('field', ['name', 'slug', 'price', 'duration_minutes', 'is_active'])
def test_patch_rejects_null_required_columns(field):
    with pytest.raises(ValidationError):
        ServiceUpdate(**{field: None})


def test_trimmed_name_must_have_two_characters():
    with pytest.raises(ValidationError):
        ServiceCreate(name=' a ', slug='a', price='10', duration_minutes=30)


def test_booking_details_rejects_other_customer():
    booking = Booking(id=uuid4(), user_id=uuid4())
    class Session:
        def get(self, model, identifier):
            return booking
    user = User(id=uuid4(), role=UserRole.CUSTOMER)
    with pytest.raises(ForbiddenError):
        booking_details(booking.id, Session(), user)
