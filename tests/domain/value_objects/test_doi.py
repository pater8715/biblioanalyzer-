"""
Unit Tests for DOI Value Object

Tests para verificar el Value Object DOI.
"""
import pytest
from domain.value_objects.doi import DOI


class TestDOIValueObject:
    """Tests para el Value Object DOI."""

    def test_doi_creation_basic(self):
        """Un DOI se crea correctamente."""
        doi = DOI("10.1000/xyz123")

        assert doi.value == "10.1000/xyz123"

    def test_doi_normalization(self):
        """El DOI se normaliza automáticamente."""
        doi = DOI("  10.1000/XYZ123  ")

        assert doi.value == "10.1000/xyz123"

    def test_doi_with_prefix_stripped(self):
        """Se eliminan prefijos comunes."""
        doi1 = DOI("doi:10.1000/xyz123")
        assert doi1.value == "10.1000/xyz123"

        doi2 = DOI("https://doi.org/10.1000/xyz123")
        assert doi2.value == "10.1000/xyz123"

        doi3 = DOI("http://dx.doi.org/10.1000/xyz123")
        assert doi3.value == "10.1000/xyz123"

    def test_doi_is_valid(self):
        """is_valid verifica el formato del DOI."""
        valid_doi = DOI("10.1000/xyz123")
        invalid_doi = DOI("not-a-doi")
        empty_doi = DOI("")

        assert valid_doi.is_valid is True
        assert invalid_doi.is_valid is False
        assert empty_doi.is_valid is False

    def test_doi_is_empty(self):
        """is_empty detecta DOIs vacíos."""
        empty_doi = DOI("")
        non_empty_doi = DOI("10.1000/xyz123")

        assert empty_doi.is_empty is True
        assert non_empty_doi.is_empty is False

    def test_doi_url_property(self):
        """url retorna la URL completa del DOI."""
        doi = DOI("10.1000/xyz123")

        assert doi.url == "https://doi.org/10.1000/xyz123"

    def test_doi_url_empty(self):
        """url retorna string vacío para DOI vacío."""
        doi = DOI("")

        assert doi.url == ""

    def test_doi_short_form(self):
        """short_form retorna el formato corto."""
        doi = DOI("10.1000/xyz123")

        assert doi.short_form == "doi:10.1000/xyz123"

    def test_doi_str_representation(self):
        """__str__ retorna el valor."""
        doi = DOI("10.1000/xyz123")

        assert str(doi) == "10.1000/xyz123"

    def test_doi_repr(self):
        """__repr__ muestra información útil."""
        doi = DOI("10.1000/xyz123")

        assert repr(doi) == "DOI('10.1000/xyz123')"

    def test_doi_equality(self):
        """Dos DOIs son iguales si tienen el mismo valor normalizado."""
        doi1 = DOI("10.1000/xyz123")
        doi2 = DOI("10.1000/XYZ123")  # Mismo DOI, diferente caso
        doi3 = DOI("10.1000/abc456")

        assert doi1 == doi2
        assert doi1 != doi3

    def test_doi_equality_with_string(self):
        """Un DOI puede compararse con string."""
        doi = DOI("10.1000/xyz123")

        assert doi == "10.1000/xyz123"
        assert doi != "10.1000/other"

    def test_doi_hash(self):
        """El hash permite usar DOI en conjuntos."""
        doi1 = DOI("10.1000/xyz123")
        doi2 = DOI("10.1000/XYZ123")

        assert hash(doi1) == hash(doi2)

        doi_set = {doi1, doi2}
        assert len(doi_set) == 1

    def test_doi_from_string(self):
        """from_string crea DOI desde string."""
        doi = DOI.from_string("doi:10.1000/xyz123")

        assert doi.value == "10.1000/xyz123"

    def test_doi_empty_factory(self):
        """empty crea un DOI vacío."""
        doi = DOI.empty()

        assert doi.is_empty is True
        assert doi.value == ""

    def test_doi_immutability(self):
        """El DOI es inmutable (frozen dataclass)."""
        doi = DOI("10.1000/xyz123")

        with pytest.raises(Exception):
            doi.value = "new-value"

    def test_doi_preserves_original(self):
        """El DOI preserva el valor original."""
        doi = DOI("DOI:10.1000/XYZ123")

        assert doi.original == "DOI:10.1000/XYZ123"
        assert doi.value == "10.1000/xyz123"