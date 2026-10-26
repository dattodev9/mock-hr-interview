from typing import Generator
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import event
from backend.app.config import settings

# SQLite connection args
connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable WAL mode and enforce Foreign Key constraints in SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

def create_db_and_tables() -> None:
    """Create all tables defined in SQLModel metadata."""
    import backend.app.models  # noqa: F401 - Register models in metadata
    SQLModel.metadata.create_all(engine)

def get_session() -> Generator[Session, None, None]:
    """Dependency for providing database sessions."""
    with Session(engine) as session:
        yield session
