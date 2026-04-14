"""
Unit Tests for TextNormalizer Service
"""
import pytest
import pandas as pd
from domain.services.normalizer_service import TextNormalizer


class TestNormalizeText:

    def test_lowercase(self):
        assert TextNormalizer.normalize_text("HELLO WORLD") == "hello world"

    def test_strips_whitespace(self):
        assert TextNormalizer.normalize_text("  hello  ") == "hello"

    def test_removes_punctuation(self):
        result = TextNormalizer.normalize_text("Hello, World!")
        assert "," not in result
        assert "!" not in result

    def test_collapses_spaces(self):
        assert TextNormalizer.normalize_text("hello   world") == "hello   world".replace("   ", " ")

    def test_non_string_returns_empty(self):
        assert TextNormalizer.normalize_text(None) == ""
        assert TextNormalizer.normalize_text(123) == ""

    def test_empty_string(self):
        assert TextNormalizer.normalize_text("") == ""


class TestNormalizeAuthorName:

    def test_basic_normalization(self):
        result = TextNormalizer.normalize_author_name("SMITH, John")
        assert "smith" in result
        assert "john" in result

    def test_removes_academic_suffixes(self):
        result = TextNormalizer.normalize_author_name("John Smith PhD")
        assert "phd" not in result
        assert "smith" in result

    def test_empty_input(self):
        assert TextNormalizer.normalize_author_name("") == ""
        assert TextNormalizer.normalize_author_name(None) == ""

    def test_lastname_firstname_format(self):
        result = TextNormalizer.normalize_author_name("García, María")
        assert "," not in result


class TestNormalizeListOfStrings:

    def test_list_input(self):
        result = TextNormalizer.normalize_list_of_strings(["Hello", "WORLD"])
        assert "hello" in result
        assert "world" in result

    def test_json_string_input(self):
        result = TextNormalizer.normalize_list_of_strings('["item1", "item2"]')
        assert len(result) == 2

    def test_plain_string_input(self):
        result = TextNormalizer.normalize_list_of_strings("single item")
        assert len(result) == 1

    def test_non_list_returns_empty(self):
        result = TextNormalizer.normalize_list_of_strings(None)
        assert result == []


class TestNormalizeAuthorsList:

    def test_authors_list(self):
        authors = ["Smith, J.", "DOE, Jane PhD"]
        result = TextNormalizer.normalize_authors_list(authors)
        assert len(result) == 2
        assert all(a == a.lower() for a in result)

    def test_filters_empty_authors(self):
        result = TextNormalizer.normalize_authors_list(["Valid Author", "", "  "])
        assert len(result) == 1


class TestNormalizeKeywordsList:

    def test_keywords_list(self):
        result = TextNormalizer.normalize_keywords_list(["Machine Learning", "AI"])
        assert len(result) == 2
        assert all(isinstance(k, str) for k in result)

    def test_filters_empty_keywords(self):
        result = TextNormalizer.normalize_keywords_list(["valid", "", None])
        assert all(k for k in result)


class TestNormalizeDataframe:

    @pytest.fixture
    def sample_df(self):
        return pd.DataFrame([
            {
                "title": "Machine Learning Applications",
                "doi": "10.1234/TEST.001",
                "authors": ["Smith, J.", "Doe, Jane"],
                "keywords": ["Machine Learning", "AI"],
            }
        ])

    def test_adds_title_norm(self, sample_df):
        result = TextNormalizer.normalize_dataframe(sample_df)
        assert "title_norm" in result.columns

    def test_adds_doi_norm(self, sample_df):
        result = TextNormalizer.normalize_dataframe(sample_df)
        assert "doi_norm" in result.columns
        assert result.iloc[0]["doi_norm"] == "10.1234/test.001"

    def test_adds_authors_norm(self, sample_df):
        result = TextNormalizer.normalize_dataframe(sample_df)
        assert "authors_norm" in result.columns

    def test_adds_keywords_norm(self, sample_df):
        result = TextNormalizer.normalize_dataframe(sample_df)
        assert "keywords_norm" in result.columns

    def test_does_not_modify_original(self, sample_df):
        original_title = sample_df.iloc[0]["title"]
        TextNormalizer.normalize_dataframe(sample_df)
        assert sample_df.iloc[0]["title"] == original_title

    def test_empty_dataframe(self):
        result = TextNormalizer.normalize_dataframe(pd.DataFrame())
        assert result.empty
