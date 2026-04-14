"""
Document DTOs - Application Layer

Data Transfer Objects para la entidad Document.
Utilizados para la comunicacion con la API y serializacion.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


@dataclass
class DocumentDTO:
    """
    DTO para lectura de documentos.

    Representa un documento completo para respuestas de API.
    """

    id: str
    title: str
    abstract: str = ""
    authors: List[str] = field(default_factory=list)
    institution: str = ""
    country: str = ""
    year: int = 0
    journal: str = ""
    doi: Optional[str] = None
    url: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    citations: int = 0
    source: str = "unknown"
    project_id: str = "default"
    status: str = "raw"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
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
    def from_dict(cls, data: dict) -> "DocumentDTO":
        """Crea un DTO desde un diccionario."""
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


@dataclass
class DocumentCreateDTO:
    """
    DTO para creacion de documentos.

    Contiene los campos necesarios para crear un nuevo documento.
    """

    title: str
    abstract: str = ""
    authors: List[str] = field(default_factory=list)
    institution: str = ""
    country: str = ""
    year: int = 0
    journal: str = ""
    doi: Optional[str] = None
    url: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    citations: int = 0
    source: str = "unknown"
    project_id: str = "default"

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
        return {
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
        }


@dataclass
class DocumentUpdateDTO:
    """
    DTO para actualizacion de documentos.

    Todos los campos son opcionales para permitir actualizaciones parciales.
    """

    title: Optional[str] = None
    abstract: Optional[str] = None
    authors: Optional[List[str]] = None
    institution: Optional[str] = None
    country: Optional[str] = None
    year: Optional[int] = None
    journal: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    keywords: Optional[List[str]] = None
    citations: Optional[int] = None
    status: Optional[str] = None

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario, omitiendo campos None."""
        result = {}
        if self.title is not None:
            result["title"] = self.title
        if self.abstract is not None:
            result["abstract"] = self.abstract
        if self.authors is not None:
            result["authors"] = self.authors
        if self.institution is not None:
            result["institution"] = self.institution
        if self.country is not None:
            result["country"] = self.country
        if self.year is not None:
            result["year"] = self.year
        if self.journal is not None:
            result["journal"] = self.journal
        if self.doi is not None:
            result["doi"] = self.doi
        if self.url is not None:
            result["url"] = self.url
        if self.keywords is not None:
            result["keywords"] = self.keywords
        if self.citations is not None:
            result["citations"] = self.citations
        if self.status is not None:
            result["status"] = self.status
        return result