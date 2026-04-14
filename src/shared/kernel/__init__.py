"""
Kernel - BiblioAnalyzer

Tipos base y errores del dominio que son compartidos
entre todas las capas de la aplicacion.

Estos tipos son independientes de frameworks y proporcionan
una base solida para la comunicacion entre capas.
"""

from .result import Result, Success, Failure
from .errors import (
    BiblioAnalyzerError,
    RepositoryError,
    NotFoundError,
    ValidationError,
    ImportError,
)

__all__ = [
    # Result type
    "Result",
    "Success",
    "Failure",
    # Errors
    "BiblioAnalyzerError",
    "RepositoryError",
    "NotFoundError",
    "ValidationError",
    "ImportError",
]