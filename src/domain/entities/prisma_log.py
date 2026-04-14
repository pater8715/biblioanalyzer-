"""
PrismaLog Entity - Dominio de BiblioAnalyzer

Entidad pura que representa un registro del flujo PRISMA
(Preferred Reporting Items for Systematic Reviews and Meta-Analyses).

Regla hexagonal: Esta clase NO debe importar nada de infrastructure.
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class PrismaLog:
    """
    Entidad que representa un registro de importacion en el flujo PRISMA.

    El flujo PRISMA tiene los siguientes estados:
    - raw: Documentos recien importados
    - excluded_year: Excluidos por rango de anos
    - excluded_duplicate: Excluidos por duplicacion
    - excluded_title_key: Excluidos por palabras clave en titulo
    - excluded_abstract: Excluidos tras revision de abstract
    - excluded_fulltext: Excluidos tras revision de texto completo
    - included: Documentos incluidos en la revision

    Attributes:
        id: Identificador unico del log
        project_id: ID del proyecto asociado
        platform: Plataforma de origen (Scopus, WoS, SciELO, etc.)
        filename: Nombre del archivo importado
        records_identified: Numero de registros identificados
        duplicates_removed: Registros duplicados removidos
        records_included: Registros finalmente incluidos
        timestamp: Fecha y hora del registro
        notes: Notas adicionales sobre la importacion
    """

    id: Optional[int] = None
    project_id: str = "default"
    platform: str = ""
    filename: str = ""
    records_identified: int = 0
    duplicates_removed: int = 0
    records_included: int = 0
    timestamp: Optional[datetime] = None
    notes: str = ""

    def __post_init__(self):
        """Inicializa el timestamp si no esta definido."""
        if self.timestamp is None:
            self.timestamp = datetime.now()

    @property
    def exclusion_rate(self) -> float:
        """
        Calcula la tasa de exclusion del registro.

        Returns:
            Porcentaje de documentos excluidos (0.0 a 1.0)
        """
        if self.records_identified == 0:
            return 0.0
        excluded = self.records_identified - self.records_included
        return excluded / self.records_identified

    @property
    def inclusion_rate(self) -> float:
        """
        Calcula la tasa de inclusion del registro.

        Returns:
            Porcentaje de documentos incluidos (0.0 a 1.0)
        """
        if self.records_identified == 0:
            return 0.0
        return self.records_included / self.records_identified

    def to_dict(self) -> dict:
        """Convierte la entidad a diccionario."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "platform": self.platform,
            "filename": self.filename,
            "records_identified": self.records_identified,
            "duplicates_removed": self.duplicates_removed,
            "records_included": self.records_included,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "notes": self.notes,
            "exclusion_rate": self.exclusion_rate,
            "inclusion_rate": self.inclusion_rate,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PrismaLog":
        """Crea una entidad PrismaLog desde un diccionario."""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        return cls(
            id=data.get("id"),
            project_id=data.get("project_id", "default"),
            platform=data.get("platform", ""),
            filename=data.get("filename", ""),
            records_identified=data.get("records_identified", 0) or 0,
            duplicates_removed=data.get("duplicates_removed", 0) or 0,
            records_included=data.get("records_included", 0) or 0,
            timestamp=timestamp,
            notes=data.get("notes", ""),
        )

    def __repr__(self) -> str:
        return (
            f"PrismaLog(id={self.id}, project='{self.project_id}', "
            f"platform='{self.platform}', identified={self.records_identified})"
        )