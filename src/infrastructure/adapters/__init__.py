"""
Adapters - Infrastructure Layer

Adaptadores que implementan las interfaces del dominio.
"""
from infrastructure.adapters.file_readers import FileReaderAdapter
from infrastructure.adapters.persistence.sqlalchemy_document_repository import SqlAlchemyDocumentRepository
from infrastructure.adapters.persistence.sqlalchemy_prisma_log_repository import SqlAlchemyPrismaLogRepository

__all__ = [
    'FileReaderAdapter',
    'SqlAlchemyDocumentRepository',
    'SqlAlchemyPrismaLogRepository',
]