"""
DocumentDB Model - Infrastructure Layer

Modelo SQLAlchemy para persistencia de documentos.
Este es un adaptador que mapea la entidad Document del dominio
a una tabla de base de datos.

Regla hexagonal: Este modelo pertenece a infrastructure,
NO al dominio. La entidad Document del dominio es independiente.
"""
from sqlalchemy import Column, String, Integer, Text
from sqlalchemy.orm import declarative_base
import json

Base = declarative_base()


class DocumentDB(Base):
    """
    Modelo ORM para documentos bibliograficos.

    Esta clase implementa el mapeo entidad-relacion para SQLAlchemy.
    Los metodos to_entity() y from_entity() convierten entre
    el modelo ORM y la entidad del dominio.
    """
    __tablename__ = "documents"

    # Identidad y proyecto
    id = Column(String, primary_key=True, index=True)
    project_id = Column(String, index=True, default="default")

    # Estado PRISMA
    status = Column(String, index=True, default="raw")

    # Contenido bibliografico
    title = Column(String, index=True)
    abstract = Column(Text, default="")
    authors_json = Column(Text, default="[]")
    institution = Column(String, default="")
    country = Column(String, default="")
    year = Column(Integer, index=True)
    journal = Column(String, default="")
    doi = Column(String, index=True, nullable=True)
    url = Column(String, nullable=True)
    keywords_json = Column(Text, default="[]")
    citations = Column(Integer, default=0)
    source = Column(String, default="unknown")

    @property
    def authors(self) -> list:
        """Deserializa la lista de autores desde JSON."""
        return json.loads(self.authors_json or '[]')

    @authors.setter
    def authors(self, value: list):
        """Serializa la lista de autores a JSON."""
        self.authors_json = json.dumps(value) if value is not None else '[]'

    @property
    def keywords(self) -> list:
        """Deserializa la lista de keywords desde JSON."""
        return json.loads(self.keywords_json or '[]')

    @keywords.setter
    def keywords(self, value: list):
        """Serializa la lista de keywords a JSON."""
        self.keywords_json = json.dumps(value) if value is not None else '[]'

    def to_entity(self):
        """
        Convierte el modelo ORM a entidad del dominio.

        Returns:
            Entidad Document del dominio
        """
        from domain.entities.document import Document

        return Document(
            id=self.id,
            title=self.title,
            abstract=self.abstract or "",
            authors=self.authors,
            institution=self.institution or "",
            country=self.country or "",
            year=self.year or 0,
            journal=self.journal or "",
            doi=self.doi,
            url=self.url,
            keywords=self.keywords,
            citations=self.citations or 0,
            source=self.source or "unknown",
            project_id=self.project_id or "default",
            status=self.status or "raw",
        )

    @classmethod
    def from_entity(cls, document) -> "DocumentDB":
        """
        Crea un modelo ORM desde una entidad del dominio.

        Args:
            document: Entidad Document del dominio

        Returns:
            Instancia de DocumentDB
        """
        return cls(
            id=document.id,
            project_id=document.project_id,
            status=document.status,
            title=document.title,
            abstract=document.abstract,
            authors_json=json.dumps(document.authors),
            institution=document.institution,
            country=document.country,
            year=document.year,
            journal=document.journal,
            doi=document.doi,
            url=document.url,
            keywords_json=json.dumps(document.keywords),
            citations=document.citations,
            source=document.source,
        )

    def __repr__(self):
        return f"<DocumentDB(id='{self.id}', title='{self.title[:30]}...', year={self.year})>"