"""Initial Serviceshub schema.

Revision ID: c7a4e1f09b32
Revises:
Create Date: 2026-12-02
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c7a4e1f09b32"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

user_role = sa.Enum("CUSTOMER", "ADMIN", name="user_role")
booking_status = sa.Enum(
    "PENDING", "CONFIRMED", "IN_PROGRESS", "COMPLETED", "CANCELLED", name="booking_status"
)


def upgrade() -> None:
    """Create the initial booking domain schema and PostgreSQL safeguards."""
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.Text(), nullable=False),
        sa.Column("role", user_role, server_default=sa.text("'CUSTOMER'"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("email = lower(email)", name="email_lowercase"),
        sa.CheckConstraint("length(btrim(full_name)) >= 2", name="full_name_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)
    op.create_index("idx_users_role_active", "users", ["role"], postgresql_where=sa.text("is_active = TRUE"))

    op.create_table(
        "services",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("duration_minutes > 0 AND duration_minutes <= 1440", name="duration_valid"),
        sa.CheckConstraint("length(btrim(name)) >= 2", name="name_nonempty"),
        sa.CheckConstraint("price >= 0", name="price_nonneg"),
        sa.CheckConstraint("slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'", name="slug_format"),
        sa.PrimaryKeyConstraint("id", name="pk_services"),
    )
    op.create_index("uq_services_slug", "services", ["slug"], unique=True)
    op.create_index(
        "idx_services_active_name", "services", ["name"], postgresql_where=sa.text("is_active = TRUE")
    )

    op.create_table(
        "bookings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("service_id", sa.Uuid(), nullable=False),
        sa.Column("booking_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("price_snapshot", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", booking_status, server_default=sa.text("'PENDING'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("price_snapshot >= 0", name="price_nonneg"),
        sa.CheckConstraint("end_time > start_time", name="time_order"),
        sa.ForeignKeyConstraint(["service_id"], ["services.id"], name="fk_bookings_service_id_services", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_bookings_user_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_bookings"),
        postgresql.ExcludeConstraint(
            ("service_id", "="),
            (sa.text("tsrange(booking_date + start_time, booking_date + end_time, '[)')"), "&&"),
            where=sa.text("status <> 'CANCELLED'"),
            name="excl_bookings_no_overlap",
            using="gist",
        ),
    )
    op.create_index(
        "idx_bookings_user_date",
        "bookings",
        ["user_id", sa.text("booking_date DESC"), sa.text("start_time DESC")],
    )
    op.create_index(
        "idx_bookings_service_date_status", "bookings", ["service_id", "booking_date", "status"]
    )


def downgrade() -> None:
    """Remove the initial schema; use only in an approved disposable environment."""
    op.drop_index("idx_bookings_service_date_status", table_name="bookings")
    op.drop_index("idx_bookings_user_date", table_name="bookings")
    op.drop_table("bookings")
    op.drop_index("idx_services_active_name", table_name="services")
    op.drop_index("uq_services_slug", table_name="services")
    op.drop_table("services")
    op.drop_index("idx_users_role_active", table_name="users")
    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_table("users")
    booking_status.drop(op.get_bind(), checkfirst=True)
    user_role.drop(op.get_bind(), checkfirst=True)
