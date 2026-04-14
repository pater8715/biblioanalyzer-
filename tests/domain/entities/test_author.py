"""
Unit Tests for Author Entity

Tests para verificar la entidad Author.
"""
import pytest
from domain.entities.author import Author


class TestAuthorEntity:
    """Tests para la entidad Author."""

    def test_author_creation_basic(self):
        """Un autor se crea con nombre."""
        author = Author(name="John Doe")

        assert author.name == "John Doe"
        assert author.normalized_name == "john doe"
        assert author.institutions == []
        assert author.document_ids == []
        assert author.total_citations == 0
        assert author.h_index == 0
        assert author.g_index == 0

    def test_author_name_normalization(self):
        """El nombre se normaliza automáticamente."""
        # Formato "Apellido, Nombre"
        author1 = Author(name="García, Juan")
        assert author1.normalized_name == "garcía juan"

        # Con sufijos académicos
        author2 = Author(name="John Smith Jr.")
        assert "jr" not in author2.normalized_name

        # Con puntos — los puntos se eliminan y las iniciales se concatenan
        author3 = Author(name="J.R.R. Tolkien")
        assert "tolkien" in author3.normalized_name

    def test_author_with_institutions(self):
        """Un autor puede tener instituciones asociadas."""
        author = Author(
            name="Jane Doe",
            institutions=["MIT", "Stanford"],
            countries=["USA"]
        )

        assert len(author.institutions) == 2
        assert author.primary_institution == "MIT"
        assert author.primary_country == "USA"

    def test_author_primary_properties_with_empty_lists(self):
        """primary_institution y primary_country son None si las listas están vacías."""
        author = Author(name="Test Author")

        assert author.primary_institution is None
        assert author.primary_country is None

    def test_author_document_count(self):
        """document_count retorna el número de documentos."""
        author = Author(
            name="Test Author",
            document_ids=["doc1", "doc2", "doc3"]
        )

        assert author.document_count == 3

    def test_author_add_document(self):
        """add_document agrega documento y actualiza citas."""
        author = Author(name="Test Author")

        author.add_document("doc-001", citations=10)
        author.add_document("doc-002", citations=5)

        assert len(author.document_ids) == 2
        assert author.total_citations == 15

    def test_author_add_document_no_duplicates(self):
        """add_document no agrega documentos duplicados."""
        author = Author(name="Test Author")

        author.add_document("doc-001", citations=10)
        author.add_document("doc-001", citations=10)  # Duplicado

        assert author.document_count == 1
        assert author.total_citations == 10  # No duplica citas

    def test_author_to_dict(self):
        """to_dict serializa correctamente."""
        author = Author(
            name="Test Author",
            institutions=["University"],
            document_ids=["doc1", "doc2"],
            h_index=5,
            g_index=7
        )

        result = author.to_dict()

        assert result["name"] == "Test Author"
        assert result["institutions"] == ["University"]
        assert result["document_count"] == 2
        assert result["h_index"] == 5
        assert result["g_index"] == 7

    def test_author_from_dict(self):
        """from_dict crea correctamente una entidad."""
        data = {
            "name": "Test Author",
            "institutions": ["University A", "University B"],
            "countries": ["Country A"],
            "document_ids": ["doc1"],
            "total_citations": 50,
            "h_index": 10,
            "g_index": 15
        }

        author = Author.from_dict(data)

        assert author.name == "Test Author"
        assert len(author.institutions) == 2
        assert author.h_index == 10
        assert author.g_index == 15

    def test_author_equality(self):
        """Dos autores son iguales si tienen el mismo nombre normalizado."""
        author1 = Author(name="John Doe")
        author2 = Author(name="JOHN DOE")  # Mismo nombre normalizado
        author3 = Author(name="Jane Doe")  # Diferente nombre

        assert author1 == author2  # Mismo nombre normalizado
        assert author1 != author3  # Diferente nombre

    def test_author_hash(self):
        """El hash se basa en el nombre normalizado."""
        author1 = Author(name="John Doe")
        author2 = Author(name="JOHN DOE")

        # Mismo hash para mismo nombre normalizado
        assert hash(author1) == hash(author2)

        # Se puede usar en conjuntos
        author_set = {author1, author2}
        assert len(author_set) == 1  # Solo uno porque son "iguales"

    def test_author_repr(self):
        """__repr__ muestra información útil."""
        author = Author(name="Test Author", document_ids=["d1", "d2"], h_index=5)

        repr_str = repr(author)

        assert "Test Author" in repr_str
        assert "docs=2" in repr_str
        assert "h=5" in repr_str