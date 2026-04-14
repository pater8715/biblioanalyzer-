"""
Analysis Result DTOs - Application Layer

DTOs para resultados de analisis bibliometricos y redes.
Utilizados para serializar respuestas de la API.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional


@dataclass
class NetworkStatsDTO:
    """
    DTO para estadisticas de red.

    Contiene metricas basicas de un grafo de coautoria o co-palabras.
    """

    nodes: int = 0
    edges: int = 0
    density: float = 0.0
    components: int = 0
    avg_clustering: Optional[float] = None
    avg_path_length: Optional[float] = None

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
        result = {
            "nodes": self.nodes,
            "edges": self.edges,
            "density": self.density,
            "components": self.components,
        }
        if self.avg_clustering is not None:
            result["avg_clustering"] = self.avg_clustering
        if self.avg_path_length is not None:
            result["avg_path_length"] = self.avg_path_length
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "NetworkStatsDTO":
        """Crea un DTO desde un diccionario."""
        return cls(
            nodes=data.get("nodes", 0),
            edges=data.get("edges", 0),
            density=data.get("density", 0.0),
            components=data.get("components", 0),
            avg_clustering=data.get("avg_clustering"),
            avg_path_length=data.get("avg_path_length"),
        )


@dataclass
class ImpactIndicatorsDTO:
    """
    DTO para indicadores de impacto bibliometrico.

    Contiene metricas agregadas del corpus.
    """

    total_citations: int = 0
    average_citations: float = 0.0
    h_index: int = 0
    g_index: int = 0
    citation_rate: float = 0.0

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
        return {
            "total_citations": self.total_citations,
            "average_citations": round(self.average_citations, 4),
            "h_index": self.h_index,
            "g_index": self.g_index,
            "citation_rate": round(self.citation_rate, 4),
        }


@dataclass
class AnalysisResultDTO:
    """
    DTO para resultados de analisis bibliometrico.

    Contiene todas las metricas y estadisticas de un analisis completo.
    """

    total_documents: int = 0
    yearly_distribution: Dict[int, int] = field(default_factory=dict)
    impact_indicators: Dict[str, Any] = field(default_factory=dict)
    top_authors: Dict[str, int] = field(default_factory=dict)
    top_journals: Dict[str, int] = field(default_factory=dict)
    citation_distribution: Dict[str, int] = field(default_factory=dict)
    yearly_citations: Dict[int, int] = field(default_factory=dict)
    network_stats: Dict[str, Any] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    author_indices: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
        return {
            "total_documents": self.total_documents,
            "yearly_distribution": self.yearly_distribution,
            "impact_indicators": self.impact_indicators,
            "top_authors": self.top_authors,
            "top_journals": self.top_journals,
            "citation_distribution": self.citation_distribution,
            "yearly_citations": self.yearly_citations,
            "network_stats": self.network_stats,
            "recommendations": self.recommendations,
            "author_indices": self.author_indices,
            "errors": self.errors if self.errors else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AnalysisResultDTO":
        """Crea un DTO desde un diccionario."""
        return cls(
            total_documents=data.get("total_documents", 0),
            yearly_distribution=data.get("yearly_distribution", {}),
            impact_indicators=data.get("impact_indicators", {}),
            top_authors=data.get("top_authors", {}),
            top_journals=data.get("top_journals", {}),
            citation_distribution=data.get("citation_distribution", {}),
            yearly_citations=data.get("yearly_citations", {}),
            network_stats=data.get("network_stats", {}),
            recommendations=data.get("recommendations", []),
            author_indices=data.get("author_indices", {}),
            errors=data.get("errors", []),
        )


@dataclass
class PrismaSummaryDTO:
    """
    DTO para resumen del flujo PRISMA.

    Contiene el conteo de documentos en cada etapa.
    """

    identified: int = 0
    included: int = 0
    steps: Dict[str, int] = field(default_factory=dict)
    platforms: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convierte el DTO a diccionario."""
        return {
            "identified": self.identified,
            "included": self.included,
            "steps": self.steps,
            "platforms": self.platforms,
        }