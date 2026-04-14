"""
Database Configuration - Infrastructure Layer

Configuracion y session management para SQLAlchemy.
"""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

import os

# Engine global (lazy initialization)
_engine = None
_SessionLocal = None


def _get_db_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./biblioanalyzer.db")


def get_engine():
    """
    Obtiene o crea el engine de SQLAlchemy.

    Returns:
        Engine de SQLAlchemy
    """
    global _engine

    if _engine is None:
        db_url = _get_db_url()

        if "sqlite" in db_url:
            _engine = create_engine(
                db_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
        else:
            _engine = create_engine(db_url)

    return _engine


def get_session_local():
    """
    Obtiene o crea la factory de sesiones.

    Returns:
        SessionLocal factory
    """
    global _SessionLocal

    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_engine()
        )

    return _SessionLocal


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager para obtener una sesion de base de datos.

    Yields:
        Session de SQLAlchemy

    Example:
        with get_db_session() as session:
            repo = SqlAlchemyDocumentRepository(session)
            documents = await repo.find_all()
    """
    SessionLocal = get_session_local()
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db():
    """
    Dependency para FastAPI.

    Yields:
        Session de SQLAlchemy
    """
    SessionLocal = get_session_local()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Inicializa la base de datos creando las tablas.
    """
    from infrastructure.adapters.persistence.models.document_db import Base as DocumentBase
    from infrastructure.adapters.persistence.models.prisma_log_db import Base as PrismaLogBase

    engine = get_engine()

    # Crear todas las tablas
    DocumentBase.metadata.create_all(bind=engine)
    PrismaLogBase.metadata.create_all(bind=engine)