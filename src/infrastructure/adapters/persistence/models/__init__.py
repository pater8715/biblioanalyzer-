"""
ORM Models - Infrastructure Layer

Modelos SQLAlchemy para persistencia.
Estos modelos son adaptadores que mapean entidades del dominio
a tablas de base de datos.
"""
from .document_db import DocumentDB
from .prisma_log_db import PrismaLogDB

__all__ = ["DocumentDB", "PrismaLogDB"]