"""
Value Objects - Dominio de BiblioAnalyzer

Los Value Objects son objetos inmutables que representan conceptos
del dominio sin identidad propia. Se definen por sus atributos.

Regla hexagonal: Estos objetos NO deben importar nada de infrastructure.
"""

from .doi import DOI
from .document_status import DocumentStatus

__all__ = ["DOI", "DocumentStatus"]