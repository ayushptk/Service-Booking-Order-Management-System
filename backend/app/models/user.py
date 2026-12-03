"""User ORM entity."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, Enum, Index, String, Text, text
from sqlalchemy.orm import Mapped, relationship, mapped_column, validates
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.enums import UserRole
from app.models.mixins import TimestampMixin


class User(TimestampMixin, Base):
    """A customer or administrator account.

    Accounts are soft-deactivated instead of deleted so that booking ownership is
    retained indefinitely.
    """

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(btrim(full_name)) >= 2", name="full_name_nonempty"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        Index("uq_users_email_lower", text("lower(email)"), unique=True),
        Index(
            "idx_users_role_active",
            "role",
            postgresql_where=text("is_active = TRUE"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=True, create_constraint=True),
        nullable=False,
        default=UserRole.CUSTOMER,
        server_default=UserRole.CUSTOMER.value,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")

    bookings: Mapped[list["Booking"]] = relationship(back_populates="user", passive_deletes=True)

    @validates("email")
    def normalize_email(self, _key: str, value: str) -> str:
        """Store e-mail addresses in the normalized form required by the schema."""
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("email must not be blank")
        return normalized
