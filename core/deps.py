"""FastAPI dependencies for database sessions."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from core.db import engine


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for database sessions.

    Usage in FastAPI routes:
        @app.get("/items/{item_id}")
        def read_item(item_id: str, session: SessionDep):
            return session.get(Item, item_id)
    """
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database sessions outside of FastAPI routes.

    Auto-commits on successful exit, rolls back on exception.

    Usage in workers, scripts, or Lambda handlers:
        with get_db_context() as session:
            item = session.get(ContentItem, item_id)
            item.status = "processing"
            # No need to commit - auto-commits on exit
    """
    with Session(engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
