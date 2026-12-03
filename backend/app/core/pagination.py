"""Database-side pagination helpers for composed SQLAlchemy SELECT statements."""

from math import ceil
from typing import TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.schemas.common import PageParams

EntityT = TypeVar("EntityT")


def paginate(db: Session, statement: Select[tuple[EntityT]], params: PageParams) -> tuple[list[EntityT], int, int]:
    """Run bounded page and count queries without materializing the full result set."""
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    items = list(db.scalars(statement.limit(params.page_size).offset(params.offset)))
    return items, total, ceil(total / params.page_size) if total else 0
