"""Alembic configuration and revision-chain tests without a live database."""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_alembic_has_one_initial_head_and_no_url_in_ini() -> None:
    """Migration history is versioned while connection secrets stay external."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)

    assert config.get_main_option("sqlalchemy.url") == ""
    assert script.get_heads() == ["c7a4e1f09b32"]
    revision = script.get_revision("c7a4e1f09b32")
    assert revision is not None
    assert revision.down_revision is None


def test_initial_revision_contains_postgresql_integrity_guarantees() -> None:
    """The initial schema revision includes all model-layer database safeguards."""
    revision_path = BACKEND_DIR / "alembic" / "versions" / "c7a4e1f09b32_initial_serviceshub_schema.py"
    contents = revision_path.read_text(encoding="utf-8")

    for expected in (
        "CREATE EXTENSION IF NOT EXISTS btree_gist",
        "ExcludeConstraint",
        "uq_users_email_lower",
        "idx_bookings_user_date",
        "ondelete=\"RESTRICT\"",
        "Numeric(precision=10, scale=2)",
    ):
        assert expected in contents
