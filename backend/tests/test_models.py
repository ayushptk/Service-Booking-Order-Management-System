"""ORM metadata and model behavior tests."""

from decimal import Decimal

from sqlalchemy import CheckConstraint, inspect
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from app.db.base import Base
from app.models import Booking, BookingStatus, Service, User, UserRole


def test_models_register_expected_tables_and_relationships() -> None:
    """Importing models must register the complete relational schema."""
    assert set(Base.metadata.tables) == {"users", "services", "bookings"}
    assert inspect(User).relationships["bookings"].mapper.class_ is Booking
    assert inspect(Service).relationships["bookings"].mapper.class_ is Booking
    assert inspect(Booking).relationships["user"].mapper.class_ is User
    assert inspect(Booking).relationships["service"].mapper.class_ is Service


def test_booking_foreign_keys_restrict_deletion_and_indexes_support_queries() -> None:
    """Bookings retain history and have the ownership/scheduling query indexes."""
    foreign_keys = {foreign_key.name: foreign_key for foreign_key in Booking.__table__.foreign_key_constraints}
    assert foreign_keys["fk_bookings_user_id_users"].ondelete == "RESTRICT"
    assert foreign_keys["fk_bookings_service_id_services"].ondelete == "RESTRICT"
    assert {index.name for index in Booking.__table__.indexes} == {
        "idx_bookings_user_date",
        "idx_bookings_service_date_status",
    }
    assert "uq_users_email_lower" in {index.name for index in User.__table__.indexes}
    assert "idx_services_active_name" in {index.name for index in Service.__table__.indexes}


def test_model_types_constraints_and_postgresql_booking_ddl() -> None:
    """The mapped types and PostgreSQL-only exclusion safeguard match the schema."""
    assert Service.__table__.c.price.type.precision == 10
    assert Service.__table__.c.price.type.scale == 2
    assert Booking.__table__.c.price_snapshot.type.precision == 10
    assert Booking.__table__.c.price_snapshot.type.scale == 2
    assert Booking.__table__.c.status.type.enum_class is BookingStatus
    assert User.__table__.c.role.type.enum_class is UserRole
    checks = {constraint.name for constraint in Booking.__table__.constraints if isinstance(constraint, CheckConstraint)}
    assert {"ck_bookings_time_order", "ck_bookings_price_nonneg"}.issubset(checks)

    ddl = str(CreateTable(Booking.__table__).compile(dialect=postgresql.dialect()))
    assert "EXCLUDE USING gist" in ddl
    assert "status <> 'CANCELLED'" in ddl
    email_index = next(index for index in User.__table__.indexes if index.name == "uq_users_email_lower")
    assert "lower(email)" in str(CreateIndex(email_index).compile(dialect=postgresql.dialect()))


def test_email_is_normalized_and_new_booking_retains_its_supplied_snapshot() -> None:
    """Email normalization and Decimal snapshots avoid common data-quality mistakes."""
    user = User(full_name="Ada Lovelace", email=" Ada@Example.COM ", hashed_password="hash")
    booking = Booking(price_snapshot=Decimal("42.50"))

    assert user.email == "ada@example.com"
    assert booking.price_snapshot == Decimal("42.50")
