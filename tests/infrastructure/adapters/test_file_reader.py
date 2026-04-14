"""
Unit Tests for FileReaderAdapter
"""
import pytest
import pandas as pd
from infrastructure.adapters.file_readers import FileReaderAdapter


SAMPLE_CSV = b"""title,authors,year,doi,abstract,keywords,cited by,source title
Machine Learning in Health,Smith J.;Doe J.,2021,10.1/a,Abstract one.,ML;Health,15,Journal A
Deep Learning Review,Brown A.,2020,10.1/b,Abstract two.,DL;AI,30,Journal B
"""

SAMPLE_BIB = b"""@article{ref1,
  title={Graph Neural Networks},
  author={Alice Smith and Bob Jones},
  journal={AI Journal},
  year={2022},
  doi={10.2/x},
  abstract={An overview of GNNs.},
  keywords={GNN, Graph, Neural Networks}
}
@article{ref2,
  title={Transformer Models},
  author={Carol White},
  journal={ML Journal},
  year={2023},
  doi={10.2/y},
  abstract={Attention is all you need.},
  keywords={Transformer, NLP}
}
"""

SAMPLE_RIS = b"""TY  - JOUR
TI  - Reinforcement Learning Applications
AU  - Torres, M.
PY  - 2021
DO  - 10.3/z
AB  - Study of RL in robotics.
KW  - RL
KW  - Robotics
ER  -
TY  - JOUR
TI  - Federated Learning Survey
AU  - Kim, S.
PY  - 2022
DO  - 10.3/w
AB  - Survey of federated learning.
KW  - Federated Learning
ER  -
"""


class TestReadCSV:

    def test_returns_dataframe(self):
        df = FileReaderAdapter.read_csv(SAMPLE_CSV)
        assert isinstance(df, pd.DataFrame)

    def test_has_rows(self):
        df = FileReaderAdapter.read_csv(SAMPLE_CSV)
        assert len(df) == 2

    def test_has_title_column(self):
        df = FileReaderAdapter.read_csv(SAMPLE_CSV)
        assert "title" in df.columns

    def test_authors_parsed_as_list(self):
        df = FileReaderAdapter.read_csv(SAMPLE_CSV)
        assert isinstance(df.iloc[0]["authors"], list)

    def test_empty_bytes_returns_empty(self):
        df = FileReaderAdapter.read_csv(b"")
        assert df.empty


class TestReadBibtex:

    def test_returns_dataframe(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert isinstance(df, pd.DataFrame)

    def test_has_rows(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert len(df) == 2

    def test_has_title_column(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert "title" in df.columns

    def test_title_without_braces(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert "{" not in df.iloc[0]["title"]
        assert "}" not in df.iloc[0]["title"]

    def test_authors_parsed_as_list(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert isinstance(df.iloc[0]["authors"], list)
        assert len(df.iloc[0]["authors"]) == 2

    def test_year_parsed(self):
        df = FileReaderAdapter.read_bibtex(SAMPLE_BIB)
        assert df.iloc[0]["year"] == 2022


class TestReadRIS:

    def test_returns_dataframe(self):
        df = FileReaderAdapter.read_ris(SAMPLE_RIS)
        assert isinstance(df, pd.DataFrame)

    def test_has_rows(self):
        df = FileReaderAdapter.read_ris(SAMPLE_RIS)
        assert len(df) == 2

    def test_has_title_column(self):
        df = FileReaderAdapter.read_ris(SAMPLE_RIS)
        assert "title" in df.columns


class TestReadFile:

    def test_dispatch_csv(self):
        df = FileReaderAdapter.read_file(SAMPLE_CSV, "csv")
        assert not df.empty

    def test_dispatch_bib(self):
        df = FileReaderAdapter.read_file(SAMPLE_BIB, "bib")
        assert not df.empty

    def test_dispatch_ris(self):
        df = FileReaderAdapter.read_file(SAMPLE_RIS, "ris")
        assert not df.empty

    def test_unsupported_format_raises(self):
        with pytest.raises(ValueError):
            FileReaderAdapter.read_file(b"data", "xlsx")
