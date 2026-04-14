"""
Entities del dominio - BiblioAnalyzer

Las entidades son objetos del dominio con identidad unica y ciclo de vida.
Son independientes de frameworks y persistencia.
"""

from .document import Document
from .author import Author
from .prisma_log import PrismaLog

__all__ = ["Document", "Author", "PrismaLog"]