"""
Import Documents Use Case - Application Layer

Caso de uso para importar documentos desde archivos externos.
Orquesta la lectura de archivos, normalizacion y persistencia.

Regla hexagonal: Este caso de uso depende solo del dominio,
no de implementaciones concretas de infrastructure.
"""
from typing import List, Optional
import pandas as pd
from dataclasses import dataclass, field

from domain.repositories.document_repository import IDocumentRepository
from domain.repositories.prisma_log_repository import IPrismaLogRepository


@dataclass
class ImportResult:
    """Resultado de una operacion de importacion."""
    success: bool
    records_identified: int = 0
    records_imported: int = 0
    duplicates_found: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class ImportDocumentsUseCase:
    """
    Caso de uso para importar documentos bibliograficos.

    Este caso de uso coordina:
    1. Lectura de archivos (delegado a adaptador de archivos)
    2. Normalizacion de datos (servicio de dominio)
    3. Deduplicacion (servicio de dominio)
    4. Persistencia (repositorio)

    Attributes:
        document_repository: Repositorio de documentos (inyectado)
        prisma_log_repository: Repositorio de logs PRISMA (inyectado)
    """

    def __init__(
        self,
        document_repository: IDocumentRepository,
        prisma_log_repository: IPrismaLogRepository
    ):
        self._document_repository = document_repository
        self._prisma_log_repository = prisma_log_repository

    async def execute(
        self,
        df: pd.DataFrame,
        project_id: str,
        source: str = "unknown",
        filename: str = ""
    ) -> ImportResult:
        """
        Ejecuta la importacion de documentos.

        Args:
            df: DataFrame con los documentos a importar
            project_id: ID del proyecto
            source: Fuente de los datos (Scopus, WoS, etc.)
            filename: Nombre del archivo original

        Returns:
            ImportResult con el resultado de la operacion
        """
        result = ImportResult(success=True)

        try:
            if df.empty:
                result.warnings.append("El archivo esta vacio")
                return result

            # Contar registros identificados
            result.records_identified = len(df)

            # Sobreescribir source con el nombre de plataforma del usuario
            # (el FileReaderAdapter lo pone como 'csv'/'ris'/'bib' por defecto)
            df = df.copy()
            df["source"] = source

            # Insertar documentos con estado "raw"
            inserted = await self._document_repository.bulk_insert(
                df,
                project_id=project_id,
                status="raw"
            )

            result.records_imported = inserted

            # Registrar en el log PRISMA
            from domain.entities.prisma_log import PrismaLog
            log = PrismaLog(
                project_id=project_id,
                platform=source,
                filename=filename,
                records_identified=result.records_identified,
                duplicates_removed=0,
                records_included=inserted
            )
            await self._prisma_log_repository.save(log)

        except Exception as e:
            result.success = False
            result.errors.append(str(e))

        return result

    async def import_from_normalized(
        self,
        df: pd.DataFrame,
        project_id: str,
        source: str = "unknown"
    ) -> ImportResult:
        """
        Importa documentos ya normalizados.

        Este metodo asume que los datos ya han sido procesados
        por los servicios de normalizacion.

        Args:
            df: DataFrame normalizado
            project_id: ID del proyecto
            source: Fuente de los datos

        Returns:
            ImportResult con el resultado
        """
        return await self.execute(df, project_id, source)