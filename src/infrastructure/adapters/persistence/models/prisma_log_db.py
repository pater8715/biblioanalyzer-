"""
PrismaLogDB Model - Infrastructure Layer

Modelo SQLAlchemy para persistencia de logs PRISMA.
Este es un adaptador que mapea la entidad PrismaLog del dominio
a una tabla de base de datos.
"""
from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class PrismaLogDB(Base):
    """
    Modelo ORM para logs del flujo PRISMA.

    Registra cada importacion y sus estadisticas
    para el seguimiento del proceso de revision sistematica.
    """
    __tablename__ = "prisma_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String, index=True)
    platform = Column(String)  # Scopus, WoS, SciELO, Redalyc, etc.
    filename = Column(String)
    records_identified = Column(Integer)
    duplicates_removed = Column(Integer)
    records_included = Column(Integer)
    timestamp = Column(String)  # ISO format datetime

    def to_entity(self):
        """
        Convierte el modelo ORM a entidad del dominio.

        Returns:
            Entidad PrismaLog del dominio
        """
        from datetime import datetime
        from domain.entities.prisma_log import PrismaLog

        timestamp = None
        if self.timestamp:
            try:
                timestamp = datetime.fromisoformat(self.timestamp)
            except ValueError:
                pass

        return PrismaLog(
            id=self.id,
            project_id=self.project_id,
            platform=self.platform,
            filename=self.filename,
            records_identified=self.records_identified,
            duplicates_removed=self.duplicates_removed,
            records_included=self.records_included,
            timestamp=timestamp,
        )

    @classmethod
    def from_entity(cls, log) -> "PrismaLogDB":
        """
        Crea un modelo ORM desde una entidad del dominio.

        Args:
            log: Entidad PrismaLog del dominio

        Returns:
            Instancia de PrismaLogDB
        """
        timestamp_str = None
        if log.timestamp:
            timestamp_str = log.timestamp.isoformat()

        return cls(
            id=log.id,
            project_id=log.project_id,
            platform=log.platform,
            filename=log.filename,
            records_identified=log.records_identified,
            duplicates_removed=log.duplicates_removed,
            records_included=log.records_included,
            timestamp=timestamp_str,
        )

    def __repr__(self):
        return f"<PrismaLogDB(id={self.id}, project='{self.project_id}', platform='{self.platform}')>"