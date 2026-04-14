"""
DOI Value Object - Dominio de BiblioAnalyzer

Value Object inmutable para representar Digital Object Identifiers.

Regla hexagonal: Esta clase NO debe importar nada de infrastructure.
"""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class DOI:
    """
    Value Object que representa un Digital Object Identifier (DOI).

    Los DOIs son identificadores unicos y persistentes para documentos
    academicos. Este Value Object encapsula la validacion y normalizacion.

    Attributes:
        value: El valor del DOI normalizado
        original: El valor original sin normalizar (opcional)

    Example:
        >>> doi = DOI("10.1000/xyz123")
        >>> doi.is_valid
        True
        >>> doi.url
        'https://doi.org/10.1000/xyz123'
    """

    value: str
    original: str = ""

    # Patron para validar DOIs
    DOI_PATTERN = re.compile(r'^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$')

    def __post_init__(self):
        """
        Normaliza y valida el DOI despues de la inicializacion.
        Usa object.__setattr__ porque el dataclass es frozen.
        """
        if not self.original:
            object.__setattr__(self, 'original', self.value)

        # Normalizar: minusculas, sin espacios
        normalized = str(self.value).lower().strip() if self.value else ""

        # Remover prefijo 'doi:' o URL si existe
        normalized = re.sub(r'^(doi:\s*|https?://doi\.org/|https?://dx\.doi\.org/)', '', normalized)

        object.__setattr__(self, 'value', normalized)

    @property
    def is_valid(self) -> bool:
        """
        Verifica si el DOI tiene un formato valido.

        Returns:
            True si el DOI coincide con el patron estandar
        """
        if not self.value:
            return False
        return bool(self.DOI_PATTERN.match(self.value))

    @property
    def is_empty(self) -> bool:
        """Retorna True si el DOI esta vacio."""
        return not self.value or len(self.value.strip()) == 0

    @property
    def url(self) -> str:
        """
        Retorna la URL completa del DOI.

        Returns:
            URL en formato https://doi.org/{doi}
        """
        if self.is_empty:
            return ""
        return f"https://doi.org/{self.value}"

    @property
    def short_form(self) -> str:
        """
        Retorna la forma corta del DOI (sin URL).

        Returns:
            DOI en formato 'doi:{value}'
        """
        if self.is_empty:
            return ""
        return f"doi:{self.value}"

    def __str__(self) -> str:
        """Representacion como string."""
        return self.value

    def __repr__(self) -> str:
        return f"DOI('{self.value}')"

    def __eq__(self, other) -> bool:
        """Dos DOIs son iguales si tienen el mismo valor normalizado."""
        if not isinstance(other, DOI):
            if isinstance(other, str):
                return self.value == DOI(other).value
            return False
        return self.value == other.value

    def __hash__(self) -> int:
        """Hash basado en el valor normalizado."""
        return hash(self.value)

    @classmethod
    def from_string(cls, doi_string: str) -> "DOI":
        """
        Crea un DOI desde un string, extrayendo si es necesario.

        Args:
            doi_string: String que puede contener un DOI

        Returns:
            Instancia de DOI
        """
        return cls(doi_string)

    @classmethod
    def empty(cls) -> "DOI":
        """Crea un DOI vacio."""
        return cls("")