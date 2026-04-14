"""
Author Entity - Dominio de BiblioAnalyzer

Entidad pura que representa un autor academico.
Util para estadisticas y redes de coautoria.

Regla hexagonal: Esta clase NO debe importar nada de infrastructure.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Author:
    """
    Entidad que representa un autor academico.

    Esta entidad se utiliza para construir redes de coautoria
    y calcular metricas bibliometricas por autor.

    Attributes:
        name: Nombre normalizado del autor
        normalized_name: Nombre en formato normalizado para comparaciones
        institutions: Lista de instituciones asociadas
        countries: Paises de afiliacion
        document_ids: IDs de documentos donde aparece
        total_citations: Total de citas acumuladas
        h_index: Indice-H calculado
        g_index: Indice-G calculado
    """

    name: str
    normalized_name: str = ""
    institutions: List[str] = field(default_factory=list)
    countries: List[str] = field(default_factory=list)
    document_ids: List[str] = field(default_factory=list)
    total_citations: int = 0
    h_index: int = 0
    g_index: int = 0

    def __post_init__(self):
        """Normaliza el nombre despues de la inicializacion."""
        if not self.normalized_name:
            self.normalized_name = self._normalize_name(self.name)

    @staticmethod
    def _normalize_name(name: str) -> str:
        """
        Normaliza un nombre de autor para comparaciones.

        Convierte a minusculas, elimina sufijos academicos,
        y estandariza el formato "Apellido, Nombre" -> "apellido nombre".
        """
        if not name or not isinstance(name, str):
            return ""

        import re
        normalized = name.lower().strip()

        # Eliminar sufijos academicos
        suffixes = r'\b(jr\.?|sr\.?|ii|iii|iv|ph\.?d\.?|m\.?d\.?|m\.?sc\.?|dr\.?)\b'
        normalized = re.sub(suffixes, '', normalized)

        # Convertir "Apellido, Nombre" -> "apellido nombre"
        if ',' in normalized:
            parts = [p.strip() for p in normalized.split(',', 1)]
            normalized = f"{parts[0]} {parts[1]}" if len(parts) == 2 else parts[0]

        # Limpiar puntos y caracteres especiales
        normalized = re.sub(r'\.', '', normalized)
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized).strip()

        return normalized

    @property
    def document_count(self) -> int:
        """Retorna el numero de documentos del autor."""
        return len(self.document_ids)

    @property
    def primary_institution(self) -> Optional[str]:
        """Retorna la institucion principal del autor."""
        return self.institutions[0] if self.institutions else None

    @property
    def primary_country(self) -> Optional[str]:
        """Retorna el pais principal del autor."""
        return self.countries[0] if self.countries else None

    def add_document(self, document_id: str, citations: int = 0) -> None:
        """
        Agrega un documento al autor.

        Args:
            document_id: ID del documento
            citations: Citas de ese documento especifico
        """
        if document_id not in self.document_ids:
            self.document_ids.append(document_id)
            self.total_citations += citations

    def to_dict(self) -> dict:
        """Convierte la entidad a diccionario."""
        return {
            "name": self.name,
            "normalized_name": self.normalized_name,
            "institutions": self.institutions,
            "countries": self.countries,
            "document_ids": self.document_ids,
            "document_count": self.document_count,
            "total_citations": self.total_citations,
            "h_index": self.h_index,
            "g_index": self.g_index,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Author":
        """Crea una entidad Author desde un diccionario."""
        return cls(
            name=data.get("name", ""),
            normalized_name=data.get("normalized_name", ""),
            institutions=data.get("institutions", []) or [],
            countries=data.get("countries", []) or [],
            document_ids=data.get("document_ids", []) or [],
            total_citations=data.get("total_citations", 0) or 0,
            h_index=data.get("h_index", 0) or 0,
            g_index=data.get("g_index", 0) or 0,
        )

    def __repr__(self) -> str:
        return f"Author(name='{self.name}', docs={self.document_count}, h={self.h_index})"

    def __eq__(self, other) -> bool:
        """Dos autores son iguales si tienen el mismo nombre normalizado."""
        if not isinstance(other, Author):
            return False
        return self.normalized_name == other.normalized_name

    def __hash__(self) -> int:
        """Hash basado en el nombre normalizado para usar en conjuntos."""
        return hash(self.normalized_name)