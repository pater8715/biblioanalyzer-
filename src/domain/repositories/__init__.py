"""
Repository Interfaces - Dominio de BiblioAnalyzer

Los repositorios son interfaces (puertos) que definen el contrato
para la persistencia de entidades. Son abstracciones puras del dominio.

Regla hexagonal: Estas interfaces definen QUE hace, no COMO.
Las implementaciones concretas van en infrastructure/adapters/persistence/.
"""

from .document_repository import IDocumentRepository
from .prisma_log_repository import IPrismaLogRepository
from .author_repository import IAuthorRepository

__all__ = [
    "IDocumentRepository",
    "IPrismaLogRepository",
    "IAuthorRepository",
]