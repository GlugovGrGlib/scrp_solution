"""SQLAlchemy database engine configuration."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from core.config import settings
from core.models import Base

engine: Engine = create_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=3600,
)


def init_db() -> None:
    """Create all database tables."""
    Base.metadata.create_all(engine)
