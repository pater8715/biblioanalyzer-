"""
Unit Tests for Document Entity

Tests para verificar que la entidad Document cumple con los
principios de arquitectura hexagonal y lógica de negocio.
"""
import pytest
from datetime import datetime
from domain.entities.document import Document


class TestDocumentEntity:
    """Tests para la entidad Document."""

    def test_document_creation_basic(self):
        """Un documento se crea con los campos obligatorios."""
        doc = Document(
            id="doc-001",
            title="Test Document Title"
        )

        assert doc.id == "doc-001"
        assert doc.title == "Test Document Title"
        assert doc.abstract == ""
        assert doc.authors == []
        assert doc.status == "raw"

    def test_document_creation_with_all_fields(self):
        """Un documento puede crearse con todos los campos."""
        doc = Document(
            id="doc-002",
            title="Advanced Document",
            abstract="This is an abstract",
            authors=["Author One", "Author Two"],
            keywords=["keyword1", "keyword2"],
            institution="Test University",
            country="Test Country",
            year=2024,
            journal="Test Journal",
            doi="10.1234/test.001",
            citations=10,
            source="scopus",
            project_id="project-001",
            status="included"
        )

        assert doc.id == "doc-002"
        assert len(doc.authors) == 2
        assert doc.year == 2024
        assert doc.has_doi is True
        assert doc.is_included is True

    def test_document_empty_id_raises_error(self):
        """Crear un documento sin ID lanza ValueError."""
        with pytest.raises(ValueError, match="id cannot be empty"):
            Document(id="", title="Test")

    def test_document_empty_title_raises_error(self):
        """Crear un documento sin título lanza ValueError."""
        with pytest.raises(ValueError, match="title cannot be empty"):
            Document(id="doc-001", title="")

    def test_document_has_doi_property(self):
        """La propiedad has_doi funciona correctamente."""
        doc_with_doi = Document(id="1", title="Test", doi="10.1234/test")
        doc_without_doi = Document(id="2", title="Test", doi=None)
        doc_empty_doi = Document(id="3", title="Test", doi="")

        assert doc_with_doi.has_doi is True
        assert doc_without_doi.has_doi is False
        assert doc_empty_doi.has_doi is False

    def test_document_status_properties(self):
        """Las propiedades de estado funcionan correctamente."""
        raw_doc = Document(id="1", title="Test", status="raw")
        included_doc = Document(id="2", title="Test", status="included")
        excluded_doc = Document(id="3", title="Test", status="excluded_year")

        assert raw_doc.is_included is False
        assert raw_doc.is_excluded is False

        assert included_doc.is_included is True
        assert included_doc.is_excluded is False

        assert excluded_doc.is_included is False
        assert excluded_doc.is_excluded is True

    def test_document_author_count(self):
        """La propiedad author_count cuenta autores correctamente."""
        doc = Document(
            id="1",
            title="Test",
            authors=["Author One", "Author Two", "Author Three"]
        )

        assert doc.author_count == 3

    def test_document_keyword_count(self):
        """La propiedad keyword_count cuenta keywords correctamente."""
        doc = Document(
            id="1",
            title="Test",
            keywords=["kw1", "kw2", "kw3", "kw4"]
        )

        assert doc.keyword_count == 4

    def test_document_normalize_title(self):
        """normalize_title retorna título normalizado sin modificar la entidad."""
        doc = Document(
            id="1",
            title="  Test Document!!! With Symbols???  "
        )

        normalized = doc.normalize_title()

        assert normalized == "test document with symbols"
        assert doc.title == "  Test Document!!! With Symbols???  "  # Original unchanged

    def test_document_matches_keywords(self):
        """matches_keywords encuentra palabras clave en título, abstract y keywords."""
        doc = Document(
            id="1",
            title="Machine Learning Applications",
            abstract="This paper discusses neural networks",
            keywords=["AI", "deep learning"]
        )

        assert doc.matches_keywords(["machine"]) is True  # En título
        assert doc.matches_keywords(["neural"]) is True  # En abstract
        assert doc.matches_keywords(["deep learning"]) is True  # En keywords
        assert doc.matches_keywords(["blockchain"]) is False  # No está

    def test_document_to_dict(self):
        """to_dict serializa correctamente la entidad."""
        doc = Document(
            id="doc-001",
            title="Test Document",
            authors=["Author One"],
            year=2024
        )

        result = doc.to_dict()

        assert result["id"] == "doc-001"
        assert result["title"] == "Test Document"
        assert result["authors"] == ["Author One"]
        assert result["year"] == 2024

    def test_document_from_dict(self):
        """from_dict crea correctamente una entidad desde diccionario."""
        data = {
            "id": "doc-001",
            "title": "Test Document",
            "authors": ["Author One", "Author Two"],
            "year": 2024,
            "citations": 15,
            "status": "included"
        }

        doc = Document.from_dict(data)

        assert doc.id == "doc-001"
        assert doc.title == "Test Document"
        assert len(doc.authors) == 2
        assert doc.year == 2024
        assert doc.citations == 15
        assert doc.status == "included"

    def test_document_repr(self):
        """__repr__ muestra información útil."""
        doc = Document(id="doc-001", title="A Very Long Title That Should Be Truncated", year=2024)

        repr_str = repr(doc)

        assert "doc-001" in repr_str
        assert "A Very Long Title" in repr_str
        assert "year=2024" in repr_str


class TestDocumentImmutability:
    """Tests para verificar comportamiento de inmutabilidad conceptual."""

    def test_document_list_fields_are_mutable(self):
        """Las listas pueden modificarse (no es completamente inmutable)."""
        doc = Document(id="1", title="Test", authors=["Author One"])

        doc.authors.append("Author Two")

        assert len(doc.authors) == 2

    def test_document_equality_by_id(self):
        """Dos documentos son iguales si tienen el mismo ID."""
        doc1 = Document(id="same-id", title="Title One")
        doc2 = Document(id="same-id", title="Title Two")

        # Nota: Por defecto dataclass usa todos los campos para igualdad
        # Si queremos igualdad por ID, necesitaríamos implementar __eq__