"""
Unit Tests for BibliometricCalculator Service

Tests para verificar el servicio de cálculos bibliométricos.
"""
import pytest
import pandas as pd
from domain.services.bibliometric_service import BibliometricCalculator


class TestBibliometricCalculator:
    """Tests para BibliometricCalculator."""

    @pytest.fixture
    def sample_documents(self):
        """DataFrame de muestra con documentos bibliográficos."""
        return pd.DataFrame([
            {
                "id": "1",
                "title": "Paper One",
                "authors": ["Author A", "Author B"],
                "year": 2020,
                "citations": 10,
                "journal": "Journal A"
            },
            {
                "id": "2",
                "title": "Paper Two",
                "authors": ["Author A", "Author C"],
                "year": 2021,
                "citations": 25,
                "journal": "Journal B"
            },
            {
                "id": "3",
                "title": "Paper Three",
                "authors": ["Author B"],
                "year": 2021,
                "citations": 5,
                "journal": "Journal A"
            },
            {
                "id": "4",
                "title": "Paper Four",
                "authors": ["Author D", "Author E"],
                "year": 2022,
                "citations": 50,
                "journal": "Journal C"
            },
        ])

    def test_calculate_yearly_distribution(self, sample_documents):
        """calculate_yearly_distribution retorna distribución por año."""
        result = BibliometricCalculator.calculate_yearly_distribution(sample_documents)

        assert 2020 in result
        assert 2021 in result
        assert 2022 in result
        assert result[2020] == 1
        assert result[2021] == 2
        assert result[2022] == 1

    def test_calculate_yearly_distribution_empty(self):
        """calculate_yearly_distribution maneja DataFrame vacío."""
        result = BibliometricCalculator.calculate_yearly_distribution(pd.DataFrame())

        assert result == {}

    def test_calculate_citation_impact(self, sample_documents):
        """calculate_citation_impact calcula métricas de impacto."""
        result = BibliometricCalculator.calculate_citation_impact(sample_documents)

        assert "average_citations" in result
        assert "total_citations" in result
        assert "h_index" in result
        assert "g_index" in result
        assert result["total_citations"] == 90  # 10 + 25 + 5 + 50

    def test_calculate_citation_impact_empty(self):
        """calculate_citation_impact maneja DataFrame vacío."""
        result = BibliometricCalculator.calculate_citation_impact(pd.DataFrame())

        assert result["average_citations"] == 0
        assert result["total_citations"] == 0
        assert result["h_index"] == 0
        assert result["g_index"] == 0

    def test_calculate_top_authors(self, sample_documents):
        """calculate_top_authors retorna los autores más productivos."""
        result = BibliometricCalculator.calculate_top_authors(sample_documents, top_n=5)

        # Author A aparece en 2 papers, Author B en 2, Authors C, D, E en 1
        assert "Author A" in result
        assert result["Author A"] == 2

    def test_calculate_top_journals(self, sample_documents):
        """calculate_top_journals retorna las revistas con más publicaciones."""
        result = BibliometricCalculator.calculate_top_journals(sample_documents)

        assert "Journal A" in result
        assert result["Journal A"] == 2

    def test_calculate_author_h_index(self, sample_documents):
        """calculate_author_h_index calcula H-index por autor."""
        result = BibliometricCalculator.calculate_author_h_index(sample_documents)

        assert isinstance(result, dict)
        # Todos los autores deben tener entrada
        assert "Author A" in result

    def test_calculate_citations_per_author(self, sample_documents):
        """calculate_citations_per_author suma citas por autor."""
        result = BibliometricCalculator.calculate_citations_per_author(sample_documents)

        # Author A tiene papers con 10 + 25 = 35 citas
        assert "Author A" in result

    def test_calculate_citation_distribution(self, sample_documents):
        """calculate_citation_distribution agrupa por bandas."""
        result = BibliometricCalculator.calculate_citation_distribution(sample_documents)

        assert isinstance(result, dict)

    def test_calculate_yearly_citation_distribution(self, sample_documents):
        """calculate_yearly_citation_distribution suma citas por año."""
        result = BibliometricCalculator.calculate_yearly_citation_distribution(sample_documents)

        assert 2020 in result
        assert 2021 in result
        # 2020: 10 citas, 2021: 25 + 5 = 30 citas
        assert result[2020] == 10
        assert result[2021] == 30

    def test_generate_recommendations_empty(self):
        """generate_recommendations maneja DataFrame vacío."""
        result = BibliometricCalculator.generate_recommendations(pd.DataFrame())

        assert len(result) > 0
        assert "Carga" in result[0] or "vacío" in result[0].lower() or "básico" in result[0].lower()

    def test_generate_recommendations_with_data(self, sample_documents):
        """generate_recommendations genera sugerencias basadas en datos."""
        result = BibliometricCalculator.generate_recommendations(sample_documents)

        assert isinstance(result, list)


class TestBibliometricCalculatorEdgeCases:
    """Tests para casos edge."""

    def test_missing_columns(self):
        """Funciona con columnas faltantes."""
        df = pd.DataFrame([{"id": "1", "title": "Test"}])

        # No debe lanzar excepción
        result = BibliometricCalculator.calculate_citation_impact(df)
        assert result["h_index"] == 0

    def test_null_values(self):
        """Maneja valores nulos correctamente."""
        df = pd.DataFrame([
            {"id": "1", "title": "Test", "citations": None, "year": None}
        ])

        result = BibliometricCalculator.calculate_citation_impact(df)
        assert result["total_citations"] == 0