"""
Document Entity - Dominio de BiblioAnalyzer

Entidad pura que representa un documento bibliografico.
Sin dependencias de SQLAlchemy u otros frameworks.

Regla hexagonal: Esta clase NO debe importar nada de infrastructure.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


@dataclass
class Document:
    """
    Entidad que representa un documento bibliografico academico.

    Esta es una entidad pura del dominio, independiente de cualquier
    mecanismo de persistencia (SQLAlchemy, Pydantic, etc.).

    Attributes:
        id: Identificador unico del documento
        title: Titulo del documento
        abstract: Resumen o abstract del documento
        authors: Lista de nombres de autores
        institution: Institucion principal del documento
        country: Pais de origen
        year: Ano de publicacion
        journal: Revista o fuente de publicacion
        doi: Digital Object Identifier (opcional)
        url: URL de acceso al documento (opcional)
        keywords: Lista de palabras clave
        citations: Numero de citas recibidas
        source: Fuente de datos (Scopus, WoS, etc.)
        project_id: ID del proyecto al que pertenece
        status: Estado en el flujo PRISMA
        created_at: Fecha de creacion del registro
        updated_at: Fecha de ultima actualizacion
    """

    # Identidad
    id: str

    # Contenido bibliografico
    title: str
    abstract: str = ""
    authors: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)

    # Metadatos de publicacion
    institution: str = ""
    country: str = ""
    year: int = 0
    journal: str = ""
    doi: Optional[str] = None
    url: Optional[str] = None
    citations: int = 0

    # Fuente y proyecto
    source: str = "unknown"
    project_id: str = "default"

    # Estado PRISMA
    status: str = "raw"  # raw, included, excluded_year, excluded_duplicate, etc.

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones posteriores a la inicializacion."""
        if not self.id:
            raise ValueError("Document id cannot be empty")
        if not self.title:
            raise ValueError("Document title cannot be empty")

        # Normalizar listas vacias
        if self.authors is None:
            self.authors = []
        if self.keywords is None:
            self.keywords = []

    @property
    def has_doi(self) -> bool:
        """Retorna True si el documento tiene un DOI valido."""
        return self.doi is not None and len(self.doi.strip()) > 0

    @property
    def is_included(self) -> bool:
        """Retorna True si el documento paso el cribado PRISMA."""
        return self.status == "included"

    @property
    def is_excluded(self) -> bool:
        """Retorna True si el documento fue excluido en el cribado."""
        return self.status.startswith("excluded_")

    @property
    def author_count(self) -> int:
        """Retorna el numero de autores."""
        return len(self.authors)

    @property
    def keyword_count(self) -> int:
        """Retorna el numero de palabras clave."""
        return len(self.keywords)

    def normalize_title(self) -> str:
        """
        Retorna una version normalizada del titulo para comparaciones.
        No modifica la entidad (inmutable conceptualmente).
        """
        import re
        normalized = self.title.lower().strip()
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized)
        return normalized

    def matches_keywords(self, keywords: List[str]) -> bool:
        """
        Verifica si alguna de las palabras clave dadas aparece
        en el titulo, abstract o keywords del documento.

        Args:
            keywords: Lista de palabras clave a buscar

        Returns:
            True si encuentra al menos una coincidencia
        """
        search_text = f"{self.title} {self.abstract} {' '.join(self.keywords)}".lower()
        for kw in keywords:
            if kw.strip().lower() in search_text:
                return True
        return False

    def to_dict(self) -> dict:
        """
        Convierte la entidad a un diccionario para serializacion.
        Util para adaptadores que necesitan transportar la entidad.
        """
        return {
            "id": self.id,
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors,
            "institution": self.institution,
            "country": self.country,
            "year": self.year,
            "journal": self.journal,
            "doi": self.doi,
            "url": self.url,
            "keywords": self.keywords,
            "citations": self.citations,
            "source": self.source,
            "project_id": self.project_id,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        """
        Crea una entidad Document desde un diccionario.

        Args:
            data: Diccionario con los datos del documento

        Returns:
            Instancia de Document
        """
        return cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            abstract=data.get("abstract", ""),
            authors=data.get("authors", []) or [],
            institution=data.get("institution", ""),
            country=data.get("country", ""),
            year=data.get("year", 0) or 0,
            journal=data.get("journal", ""),
            doi=data.get("doi"),
            url=data.get("url"),
            keywords=data.get("keywords", []) or [],
            citations=data.get("citations", 0) or 0,
            source=data.get("source", "unknown"),
            project_id=data.get("project_id", "default"),
            status=data.get("status", "raw"),
        )

    def __repr__(self) -> str:
        return f"Document(id='{self.id}', title='{self.title[:50]}...', year={self.year})"