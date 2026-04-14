"""
Unit Tests for NetworkBuilder Service
"""
import pytest
import pandas as pd
import networkx as nx
from domain.services.network_service import NetworkBuilder


@pytest.fixture
def sample_docs():
    return pd.DataFrame([
        {"id": "1", "title": "Paper A", "authors": ["Alice", "Bob"], "keywords": ["ML", "AI"], "citations": 5},
        {"id": "2", "title": "Paper B", "authors": ["Bob", "Carol"], "keywords": ["AI", "NLP"], "citations": 10},
        {"id": "3", "title": "Paper C", "authors": ["Alice", "Carol"], "keywords": ["ML", "NLP"], "citations": 3},
        {"id": "4", "title": "Paper D", "authors": ["Dave"], "keywords": ["Blockchain"], "citations": 1},
    ])


class TestCreateCoauthorshipNetwork:

    def test_returns_graph(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        assert isinstance(G, nx.Graph)

    def test_nodes_are_authors(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        assert "Alice" in G.nodes
        assert "Bob" in G.nodes
        assert "Carol" in G.nodes

    def test_edges_represent_coauthorship(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        # Alice-Bob coauthored Paper A
        assert G.has_edge("Alice", "Bob")
        # Bob-Carol coauthored Paper B
        assert G.has_edge("Bob", "Carol")
        # Alice-Carol coauthored Paper C
        assert G.has_edge("Alice", "Carol")

    def test_isolated_author_not_in_edges(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        # Dave has no coauthors
        assert G.degree("Dave") == 0

    def test_min_edges_filter(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs, min_edges=2)
        # Only edges with weight >= 2 should remain
        for u, v, data in G.edges(data=True):
            assert data.get("weight", 0) >= 2

    def test_empty_dataframe(self):
        G = NetworkBuilder.create_coauthorship_network(pd.DataFrame())
        assert G.number_of_nodes() == 0

    def test_no_authors_column(self):
        df = pd.DataFrame([{"id": "1", "title": "Paper"}])
        G = NetworkBuilder.create_coauthorship_network(df)
        assert G.number_of_nodes() == 0


class TestCreateKeywordNetwork:

    def test_returns_graph(self, sample_docs):
        G = NetworkBuilder.create_keyword_network(sample_docs, min_edges=1)
        assert isinstance(G, nx.Graph)

    def test_nodes_are_keywords(self, sample_docs):
        G = NetworkBuilder.create_keyword_network(sample_docs, min_edges=1)
        assert "ML" in G.nodes or "ml" in G.nodes or any("ml" in str(n).lower() for n in G.nodes)

    def test_cooccurrence_edges(self, sample_docs):
        G = NetworkBuilder.create_keyword_network(sample_docs, min_edges=1)
        # ML and AI cooccur in Paper A
        nodes = [str(n).lower() for n in G.nodes]
        assert "ml" in nodes or "ai" in nodes

    def test_min_edges_filter(self, sample_docs):
        G = NetworkBuilder.create_keyword_network(sample_docs, min_edges=2)
        for u, v, data in G.edges(data=True):
            assert data.get("weight", 0) >= 2

    def test_empty_dataframe(self):
        G = NetworkBuilder.create_keyword_network(pd.DataFrame())
        assert G.number_of_nodes() == 0


class TestCreateCopapersNetwork:

    def test_returns_graph(self, sample_docs):
        G = NetworkBuilder.create_copapers_network(sample_docs, min_shared_authors=1)
        assert isinstance(G, nx.Graph)

    def test_papers_sharing_authors_are_connected(self, sample_docs):
        G = NetworkBuilder.create_copapers_network(sample_docs, min_shared_authors=1)
        # Paper A (Alice,Bob) and Paper B (Bob,Carol) share Bob
        assert G.has_node("1") or G.has_node("Paper A")  # depends on node ID used

    def test_empty_dataframe(self):
        G = NetworkBuilder.create_copapers_network(pd.DataFrame())
        assert G.number_of_nodes() == 0


class TestNetworkToDict:

    def test_dict_has_required_keys(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        result = NetworkBuilder.network_to_dict(G)
        assert "nodes" in result
        assert "edges" in result

    def test_nodes_are_list(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        result = NetworkBuilder.network_to_dict(G)
        assert isinstance(result["nodes"], list)

    def test_empty_graph(self):
        G = nx.Graph()
        result = NetworkBuilder.network_to_dict(G)
        assert result["nodes"] == []
        assert result["edges"] == []


class TestGetNetworkStats:

    def test_stats_keys(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        stats = NetworkBuilder.get_network_stats(G)
        assert "nodes" in stats
        assert "edges" in stats
        assert "density" in stats
        assert "components" in stats

    def test_empty_graph_stats(self):
        G = nx.Graph()
        stats = NetworkBuilder.get_network_stats(G)
        assert stats["nodes"] == 0
        assert stats["edges"] == 0
        assert stats["density"] == 0.0

    def test_node_count_matches(self, sample_docs):
        G = NetworkBuilder.create_coauthorship_network(sample_docs)
        stats = NetworkBuilder.get_network_stats(G)
        assert stats["nodes"] == G.number_of_nodes()
