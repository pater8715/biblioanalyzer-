"""
Analyze Corpus Use Case - Application Layer

Caso de uso para analizar un corpus de documentos bibliograficos.
Orquesta los calculos bibliometricos y de redes.

Regla hexagonal: Este caso de uso depende solo del dominio.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from domain.repositories.document_repository import IDocumentRepository


@dataclass
class AnalysisResult:
    """Resultado de un analisis bibliometrico."""
    total_documents: int = 0
    yearly_distribution: Dict[int, int] = field(default_factory=dict)
    impact_indicators: Dict[str, Any] = field(default_factory=dict)
    top_authors: Dict[str, int] = field(default_factory=dict)
    top_journals: Dict[str, int] = field(default_factory=dict)
    citation_distribution: Dict[str, int] = field(default_factory=dict)
    yearly_citations: Dict[int, int] = field(default_factory=dict)
    network_stats: Dict[str, Any] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


class AnalyzeCorpusUseCase:
    """
    Caso de uso para analisis bibliometrico.

    Este caso de uso coordina:
    1. Recuperacion de documentos incluidos
    2. Calculo de metricas bibliometricas
    3. Construccion de redes
    4. Generacion de recomendaciones

    Attributes:
        document_repository: Repositorio de documentos
    """

    def __init__(self, document_repository: IDocumentRepository):
        self._document_repository = document_repository

    async def execute(
        self,
        project_id: str,
        limit: int = 5000
    ) -> AnalysisResult:
        """
        Ejecuta el analisis bibliometrico completo.

        Args:
            project_id: ID del proyecto
            limit: Numero maximo de documentos a analizar

        Returns:
            AnalysisResult con todas las metricas
        """
        # Este metodo sera implementado con los servicios de dominio
        # Por ahora retornamos un resultado vacio
        result = AnalysisResult()

        try:
            # Obtener documentos incluidos
            documents = await self._document_repository.find_by_project(
                project_id=project_id,
                status="included",
                limit=limit
            )

            if not documents:
                result.errors.append("No hay documentos incluidos para analizar")
                return result

            result.total_documents = len(documents)

            # Los calculos bibliometricos se delegan a servicios de dominio
            # Estos servicios se inyectaran cuando se migre el codigo existente

        except Exception as e:
            result.errors.append(str(e))

        return result

    async def get_yearly_distribution(
        self,
        project_id: str
    ) -> Dict[int, int]:
        """
        Obtiene la distribucion de documentos por ano.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario {ano: numero_documentos}
        """
        # Implementacion pendiente de migrar servicios de dominio
        return {}

    async def get_impact_indicators(
        self,
        project_id: str,
        limit: int = 5000
    ) -> Dict[str, Any]:
        """
        Obtiene indicadores de impacto.

        Args:
            project_id: ID del proyecto
            limit: Limite de documentos

        Returns:
            Diccionario con h-index, g-index, citas promedio, etc.
        """
        # Implementacion pendiente de migrar servicios de dominio
        return {}