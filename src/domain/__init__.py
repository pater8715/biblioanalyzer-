"""
Domain Layer - BiblioAnalyzer

Esta capa contiene el nucleo del dominio, incluyendo:
- Entities: Entidades puras del dominio sin dependencias externas
- Value Objects: Objetos de valor inmutables
- Repositories: Interfaces (puertos) de repositorios
- Services: Logica de dominio pura

Regla fundamental: El dominio NO debe importar nada de infrastructure.
"""

from .entities import Document, Author, PrismaLog
from .value_objects import DOI, DocumentStatus

__all__ = [
    "Document",
    "Author",
    "PrismaLog",
    "DOI",
    "DocumentStatus",
]