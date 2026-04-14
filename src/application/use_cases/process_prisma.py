"""
Process Prisma Use Case - Application Layer

Caso de uso para procesar el flujo PRISMA (cribado).
Orquesta la deduplicacion y actualizacion de estados.

Regla hexagonal: Este caso de uso depende solo del dominio.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import pandas as pd

from domain.repositories.document_repository import IDocumentRepository
from domain.value_objects.document_status import Status


@dataclass
class PrismaProcessResult:
    """Resultado del procesamiento PRISMA."""
    success: bool = True
    processed: int = 0
    duplicates_removed: int = 0
    excluded_by_year: int = 0
    excluded_by_keywords: int = 0
    remaining_raw: int = 0
    errors: List[str] = field(default_factory=list)


class ProcessPrismaUseCase:
    """
    Caso de uso para el procesamiento del flujo PRISMA.

    Este caso de uso coordina:
    1. Deduplicacion de documentos
    2. Filtrado por ano
    3. Filtrado por palabras clave
    4. Actualizacion de estados

    Attributes:
        document_repository: Repositorio de documentos
    """

    def __init__(self, document_repository: IDocumentRepository):
        self._document_repository = document_repository

    async def process_duplicates(
        self,
        project_id: str
    ) -> PrismaProcessResult:
        """
        Ejecuta la deduplicacion de documentos.

        Args:
            project_id: ID del proyecto

        Returns:
            PrismaProcessResult con el resultado
        """
        result = PrismaProcessResult()

        try:
            # Obtener documentos raw
            raw_docs = await self._document_repository.find_by_project(
                project_id=project_id,
                status=Status.RAW.value
            )

            if not raw_docs:
                result.errors.append("No hay documentos pendientes de desduplicacion")
                return result

            result.processed = len(raw_docs)

            # La logica de deduplicacion se delega a un servicio de dominio
            # Por ahora, esta es la estructura del caso de uso

            # TODO: Implementar llamada al servicio de deduplicacion
            # duplicated_ids = await self._deduplication_service.find_duplicates(raw_docs)

            # Actualizar estados
            # for doc_id in duplicated_ids:
            #     await self._document_repository.update_status(
            #         document_id=doc_id,
            #         new_status=Status.EXCLUDED_DUPLICATE.value
            #     )

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result

    async def filter_by_year(
        self,
        project_id: str,
        min_year: int,
        max_year: int
    ) -> PrismaProcessResult:
        """
        Filtra documentos por rango de anos.

        Args:
            project_id: ID del proyecto
            min_year: Ano minimo
            max_year: Ano maximo

        Returns:
            PrismaProcessResult con el resultado
        """
        result = PrismaProcessResult()

        try:
            # Obtener documentos raw
            raw_docs = await self._document_repository.find_by_project(
                project_id=project_id,
                status=Status.RAW.value
            )

            result.processed = len(raw_docs)

            # Filtrar documentos fuera del rango (ignorar year=0 → sin dato)
            excluded_count = 0
            for doc in raw_docs:
                year = int(doc.year) if doc.year else 0
                if year > 0 and (year < min_year or year > max_year):
                    await self._document_repository.update_status(
                        document_id=doc.id,
                        new_status=Status.EXCLUDED_YEAR.value
                    )
                    excluded_count += 1

            result.excluded_by_year = excluded_count
            result.remaining_raw = result.processed - excluded_count

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result

    async def filter_by_keywords(
        self,
        project_id: str,
        keywords: List[str]
    ) -> PrismaProcessResult:
        """
        Filtra documentos por palabras clave excluidas.

        Args:
            project_id: ID del proyecto
            keywords: Lista de palabras clave a excluir

        Returns:
            PrismaProcessResult con el resultado
        """
        result = PrismaProcessResult()

        if not keywords:
            return result

        try:
            # Obtener documentos raw
            raw_docs = await self._document_repository.find_by_project(
                project_id=project_id,
                status=Status.RAW.value
            )

            result.processed = len(raw_docs)

            # Filtrar documentos que contengan las palabras clave
            excluded_count = 0
            for doc in raw_docs:
                if doc.matches_keywords(keywords):
                    await self._document_repository.update_status(
                        document_id=doc.id,
                        new_status=Status.EXCLUDED_TITLE_KEY.value
                    )
                    excluded_count += 1

            result.excluded_by_keywords = excluded_count
            result.remaining_raw = result.processed - excluded_count

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result

    async def get_prisma_summary(
        self,
        project_id: str
    ) -> Dict[str, Any]:
        """
        Obtiene el resumen del flujo PRISMA.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario con el resumen por estado
        """
        counts = await self._document_repository.count_by_status(project_id)

        return {
            "identified": sum(counts.values()),
            "included": counts.get(Status.INCLUDED.value, 0),
            "steps": {
                "raw": counts.get(Status.RAW.value, 0),
                "excluded_year": counts.get(Status.EXCLUDED_YEAR.value, 0),
                "excluded_duplicate": counts.get(Status.EXCLUDED_DUPLICATE.value, 0),
                "excluded_title_key": counts.get(Status.EXCLUDED_TITLE_KEY.value, 0),
                "excluded_abstract": counts.get(Status.EXCLUDED_ABSTRACT.value, 0),
                "excluded_fulltext": counts.get(Status.EXCLUDED_FULLTEXT.value, 0),
            }
        }