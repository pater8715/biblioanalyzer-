"""
Infrastructure Layer - BiblioAnalyzer

Capa de infraestructura que contiene adaptadores para:
- Persistencia (SQLAlchemy, etc.)
- APIs externas (FastAPI handlers)
- Lectura de archivos (CSV, RIS, BibTeX)
- UI (Streamlit adapters)

Esta capa implementa las interfaces definidas en domain/repositories.
"""

from .adapters import (
    SqlAlchemyDocumentRepository,
    SqlAlchemyPrismaLogRepository,
)
from .config.dependency_injection import Container, get_container

__all__ = [
    "SqlAlchemyDocumentRepository",
    "SqlAlchemyPrismaLogRepository",
    "Container",
    "get_container",
]