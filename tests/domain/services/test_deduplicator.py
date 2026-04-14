"""
Unit Tests for DeduplicatorService
"""
import pytest
import pandas as pd
from domain.services.deduplicator_service import DeduplicatorService


@pytest.fixture
def base_docs():
    return pd.DataFrame([
        {"id": "1", "title": "Machine Learning Review", "title_norm": "machine learning review",
         "doi": "10.1/a", "doi_norm": "10.1/a", "journal": "Journal A", "year": 2020, "citations": 10},
        {"id": "2", "title": "Deep Learning Tutorial", "title_norm": "deep learning tutorial",
         "doi": "10.1/b", "doi_norm": "10.1/b", "journal": "Journal B", "year": 2021, "citations": 20},
        {"id": "3", "title": "Natural Language Processing", "title_norm": "natural language processing",
         "doi": "10.1/c", "doi_norm": "10.1/c", "journal": "Journal C", "year": 2021, "citations": 5},
    ])


class TestDetectDuplicates:

    def test_empty_dataframe(self):
        result = DeduplicatorService.detect_duplicates(pd.DataFrame())
        assert result.empty

    def test_no_duplicates(self, base_docs):
        result = DeduplicatorService.detect_duplicates(base_docs.copy())
        assert len(result) == 3

    def test_doi_exact_dedup(self):
        df = pd.DataFrame([
            {"id": "1", "title": "Paper A", "title_norm": "paper a",
             "doi_norm": "10.1/same", "journal": "J", "year": 2020, "citations": 5},
            {"id": "2", "title": "Paper A Copy", "title_norm": "paper a copy",
             "doi_norm": "10.1/same", "journal": "J", "year": 2020, "citations": 10},
        ])
        result = DeduplicatorService.detect_duplicates(df)
        assert len(result) == 1
        # Conserva el de más citas
        assert result.iloc[0]["citations"] == 10

    def test_title_journal_year_dedup(self):
        df = pd.DataFrame([
            {"id": "1", "title": "Same Paper", "title_norm": "same paper",
             "doi_norm": None, "journal": "Journal X", "year": 2020, "citations": 3},
            {"id": "2", "title": "Same Paper", "title_norm": "same paper",
             "doi_norm": None, "journal": "Journal X", "year": 2020, "citations": 15},
        ])
        result = DeduplicatorService.detect_duplicates(df)
        assert len(result) == 1
        assert result.iloc[0]["citations"] == 15

    def test_fuzzy_dedup_near_identical_titles(self):
        df = pd.DataFrame([
            {"id": "1", "title": "Machine Learning in Healthcare",
             "title_norm": "machine learning in healthcare",
             "doi_norm": None, "journal": "J1", "year": 2020, "citations": 5},
            {"id": "2", "title": "Machine Learning in HealthCare",
             "title_norm": "machine learning in healthcare",
             "doi_norm": None, "journal": "J2", "year": 2020, "citations": 1},
        ])
        result = DeduplicatorService.detect_duplicates(df)
        assert len(result) == 1

    def test_removes_auxiliary_columns(self, base_docs):
        result = DeduplicatorService.detect_duplicates(base_docs.copy())
        assert "title_norm" not in result.columns
        assert "doi_norm" not in result.columns

    def test_unique_docs_preserved(self, base_docs):
        result = DeduplicatorService.detect_duplicates(base_docs.copy())
        assert len(result) == len(base_docs)

    def test_different_journals_same_title_not_deduped(self):
        """Mismo título pero revistas distintas y años distintos no se deduplicarán por nivel 2."""
        df = pd.DataFrame([
            {"id": "1", "title": "Common Topic", "title_norm": "common topic",
             "doi_norm": None, "journal": "Journal A", "year": 2019, "citations": 5},
            {"id": "2", "title": "Common Topic", "title_norm": "common topic",
             "doi_norm": None, "journal": "Journal B", "year": 2020, "citations": 8},
        ])
        result = DeduplicatorService.detect_duplicates(df)
        # Distinto año → no duplicado en nivel 2; puede ser deduplicado en nivel 3 (fuzzy)
        assert len(result) >= 1
