"""
Data Transfer Objects - Application Layer

DTOs para transferencia de datos entre capas y para la API.
Estos objetos son serializables y no contienen logica de negocio.
"""

from .document_dto import DocumentDTO, DocumentCreateDTO, DocumentUpdateDTO
from .analysis_result_dto import AnalysisResultDTO, NetworkStatsDTO

__all__ = [
    "DocumentDTO",
    "DocumentCreateDTO",
    "DocumentUpdateDTO",
    "AnalysisResultDTO",
    "NetworkStatsDTO",
]