"""
PrismaLog Repository Interface - Dominio de BiblioAnalyzer

Interface (puerto) que define el contrato para la persistencia
de logs del flujo PRISMA.

Regla hexagonal: El dominio define la interfaz, infrastructure la implementa.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from domain.entities.prisma_log import PrismaLog


class IPrismaLogRepository(ABC):
    """
    Interface del repositorio de logs PRISMA.

    Define las operaciones de persistencia para la entidad PrismaLog.
    Los logs PRISMA registran cada paso del proceso de revision
    sistematica (identification, screening, eligibility, inclusion).

    Metodos:
        save: Registra un nuevo log de importacion
        find_by_project: Busca logs por proyecto
        find_by_id: Busca un log por su ID
        find_by_date_range: Busca logs en un rango de fechas
        get_summary: Obtiene resumen del flujo PRISMA
    """

    @abstractmethod
    async def save(self, log: PrismaLog) -> int:
        """
        Registra un nuevo log de importacion.

        Args:
            log: Entidad PrismaLog a persistir

        Returns:
            ID del log creado

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        pass

    @abstractmethod
    async def find_by_id(self, log_id: int) -> Optional[PrismaLog]:
        """
        Busca un log por su identificador.

        Args:
            log_id: ID del log a buscar

        Returns:
            Entidad PrismaLog si existe, None si no se encuentra
        """
        pass

    @abstractmethod
    async def find_by_project(self, project_id: str) -> List[PrismaLog]:
        """
        Busca todos los logs de un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Lista de entidades PrismaLog ordenadas por fecha descendente
        """
        pass

    @abstractmethod
    async def find_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        project_id: Optional[str] = None
    ) -> List[PrismaLog]:
        """
        Busca logs en un rango de fechas.

        Args:
            start_date: Fecha de inicio
            end_date: Fecha de fin
            project_id: ID del proyecto (opcional)

        Returns:
            Lista de entidades PrismaLog
        """
        pass

    @abstractmethod
    async def get_summary(self, project_id: str) -> dict:
        """
        Obtiene un resumen del flujo PRISMA para un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario con el resumen:
            {
                "total_identified": int,
                "total_included": int,
                "total_excluded": int,
                "by_status": {"raw": int, "included": int, ...},
                "platforms": ["Scopus", "WoS", ...]
            }
        """
        pass

    @abstractmethod
    async def delete(self, log_id: int) -> bool:
        """
        Elimina un log por su ID.

        Args:
            log_id: ID del log a eliminar

        Returns:
            True si se elimino, False si no existia
        """
        pass

    @abstractmethod
    async def get_platforms(self, project_id: str) -> List[str]:
        """
        Obtiene las plataformas de origen de un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Lista de nombres de plataformas (Scopus, WoS, etc.)
        """
        pass