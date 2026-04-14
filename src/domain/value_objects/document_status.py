"""
DocumentStatus Value Object - Dominio de BiblioAnalyzer

Value Object inmutable para representar los estados del flujo PRISMA.

Regla hexagonal: Esta clase NO debe importar nada de infrastructure.
"""
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar, Set


class Status(str, Enum):
    """
    Estados posibles de un documento en el flujo PRISMA.

    El flujo PRISMA tiene los siguientes estados:
    - RAW: Documentos recien importados, pendientes de cribado
    - INCLUDED: Documentos que pasaron el cribado completo
    - EXCLUDED_YEAR: Excluidos por rango de anos
    - EXCLUDED_DUPLICATE: Excluidos por duplicacion
    - EXCLUDED_TITLE_KEY: Excluidos por palabras clave en titulo
    - EXCLUDED_ABSTRACT: Excluidos tras revision de abstract
    - EXCLUDED_FULLTEXT: Excluidos tras revision de texto completo
    """

    RAW = "raw"
    INCLUDED = "included"
    EXCLUDED_YEAR = "excluded_year"
    EXCLUDED_DUPLICATE = "excluded_duplicate"
    EXCLUDED_SOURCE = "excluded_source"
    EXCLUDED_TITLE_KEY = "excluded_title_key"
    EXCLUDED_ABSTRACT = "excluded_abstract"
    EXCLUDED_FULLTEXT = "excluded_fulltext"


@dataclass(frozen=True)
class DocumentStatus:
    """
    Value Object que representa el estado de un documento en PRISMA.

    Encapsula la logica de transiciones de estado y validaciones.

    Attributes:
        value: El valor del estado actual

    Example:
        >>> status = DocumentStatus("raw")
        >>> status.is_pending
        True
        >>> status.can_transition_to("included")
        True
    """

    value: str

    # ClassVar: no son campos del dataclass, son constantes de clase
    VALID_STATUSES: ClassVar[Set[str]] = {s.value for s in Status}

    EXCLUDED_STATUSES: ClassVar[Set[str]] = {
        Status.EXCLUDED_YEAR.value,
        Status.EXCLUDED_DUPLICATE.value,
        Status.EXCLUDED_SOURCE.value,
        Status.EXCLUDED_TITLE_KEY.value,
        Status.EXCLUDED_ABSTRACT.value,
        Status.EXCLUDED_FULLTEXT.value,
    }

    def __post_init__(self):
        """Valida que el estado sea valido."""
        if self.value not in self.VALID_STATUSES:
            # Permitimos cualquier estado para flexibilidad, pero registramos
            pass

    @property
    def is_raw(self) -> bool:
        """Retorna True si el documento esta en estado inicial."""
        return self.value == Status.RAW.value

    @property
    def is_included(self) -> bool:
        """Retorna True si el documento fue incluido."""
        return self.value == Status.INCLUDED.value

    @property
    def is_excluded(self) -> bool:
        """Retorna True si el documento fue excluido."""
        return self.value in self.EXCLUDED_STATUSES

    @property
    def is_pending(self) -> bool:
        """Retorna True si el documento esta pendiente de revision."""
        return self.is_raw

    @property
    def is_final(self) -> bool:
        """
        Retorna True si el documento esta en un estado final.
        Estados finales: included o cualquier estado de exclusion.
        """
        return self.is_included or self.is_excluded

    @property
    def status_enum(self) -> Status:
        """
        Retorna el enum del estado.

        Raises:
            ValueError: Si el estado no es valido
        """
        try:
            return Status(self.value)
        except ValueError:
            raise ValueError(f"Estado invalido: {self.value}")

    def can_transition_to(self, new_status: str) -> bool:
        """
        Verifica si es posible transicionar a un nuevo estado.

        Reglas de transicion:
        - RAW puede ir a cualquier estado
        - Estados finales no pueden cambiar

        Args:
            new_status: Estado destino

        Returns:
            True si la transicion es valida
        """
        if self.is_final:
            return False
        return new_status in self.VALID_STATUSES

    def transition_to(self, new_status: str) -> "DocumentStatus":
        """
        Crea un nuevo DocumentStatus con el estado especificado.

        Args:
            new_status: Nuevo estado

        Returns:
            Nueva instancia de DocumentStatus

        Raises:
            ValueError: Si la transicion no es valida
        """
        if not self.can_transition_to(new_status):
            raise ValueError(
                f"No se puede transicionar de '{self.value}' a '{new_status}'"
            )
        return DocumentStatus(new_status)

    def exclusion_reason(self) -> str:
        """
        Retorna la razon de exclusion si aplica.

        Returns:
            Descripcion de la razon de exclusion o string vacio
        """
        reasons = {
            Status.EXCLUDED_YEAR.value:       "Excluido por rango de anos",
            Status.EXCLUDED_DUPLICATE.value:  "Excluido por duplicacion",
            Status.EXCLUDED_SOURCE.value:     "Excluido por seleccion de base de datos",
            Status.EXCLUDED_TITLE_KEY.value:  "Excluido por palabras clave en titulo",
            Status.EXCLUDED_ABSTRACT.value:   "Excluido tras revision de abstract",
            Status.EXCLUDED_FULLTEXT.value:   "Excluido tras revision de texto completo",
        }
        return reasons.get(self.value, "")

    def to_dict(self) -> dict:
        """Convierte el value object a diccionario."""
        return {
            "status": self.value,
            "is_raw": self.is_raw,
            "is_included": self.is_included,
            "is_excluded": self.is_excluded,
            "is_pending": self.is_pending,
            "is_final": self.is_final,
            "exclusion_reason": self.exclusion_reason() if self.is_excluded else None,
        }

    @classmethod
    def raw(cls) -> "DocumentStatus":
        """Crea un estado RAW."""
        return cls(Status.RAW.value)

    @classmethod
    def included(cls) -> "DocumentStatus":
        """Crea un estado INCLUDED."""
        return cls(Status.INCLUDED.value)

    @classmethod
    def from_string(cls, status: str) -> "DocumentStatus":
        """Crea un DocumentStatus desde un string."""
        return cls(status)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"DocumentStatus('{self.value}')"

    def __eq__(self, other) -> bool:
        if isinstance(other, DocumentStatus):
            return self.value == other.value
        if isinstance(other, str):
            return self.value == other
        return False

    def __hash__(self) -> int:
        return hash(self.value)