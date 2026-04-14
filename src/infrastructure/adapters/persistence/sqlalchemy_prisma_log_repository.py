"""
SQLAlchemy PrismaLog Repository - Infrastructure Layer

Implementacion del repositorio de logs PRISMA usando SQLAlchemy.
Este adaptador implementa la interfaz IPrismaLogRepository del dominio.
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import distinct

from domain.repositories.prisma_log_repository import IPrismaLogRepository
from domain.entities.prisma_log import PrismaLog
from infrastructure.adapters.persistence.models.prisma_log_db import PrismaLogDB
from shared.kernel.errors import RepositoryError


class SqlAlchemyPrismaLogRepository(IPrismaLogRepository):
    """
    Implementacion de IPrismaLogRepository usando SQLAlchemy.

    Este adaptador maneja la persistencia de logs del flujo PRISMA,
    traduciendo entre la entidad del dominio y el modelo ORM.
    """

    def __init__(self, session: Session):
        """
        Inicializa el repositorio con una sesion de SQLAlchemy.

        Args:
            session: Sesion de SQLAlchemy para operaciones de BD
        """
        self._session = session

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
        try:
            db_model = PrismaLogDB.from_entity(log)
            self._session.add(db_model)
            self._session.commit()

            # Obtener el ID generado
            return db_model.id
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al guardar log PRISMA: {str(e)}", e)

    async def find_by_id(self, log_id: int) -> Optional[PrismaLog]:
        """
        Busca un log por su identificador.

        Args:
            log_id: ID del log a buscar

        Returns:
            Entidad PrismaLog si existe, None si no se encuentra
        """
        try:
            db_model = self._session.query(PrismaLogDB).filter_by(id=log_id).first()
            return db_model.to_entity() if db_model else None
        except Exception as e:
            raise RepositoryError(f"Error al buscar log: {str(e)}", e)

    async def find_by_project(self, project_id: str) -> List[PrismaLog]:
        """
        Busca todos los logs de un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Lista de entidades PrismaLog ordenadas por fecha descendente
        """
        try:
            db_models = (
                self._session.query(PrismaLogDB)
                .filter_by(project_id=project_id)
                .order_by(PrismaLogDB.timestamp.desc())
                .all()
            )
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al buscar logs: {str(e)}", e)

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
        try:
            start_str = start_date.isoformat()
            end_str = end_date.isoformat()

            query = self._session.query(PrismaLogDB).filter(
                PrismaLogDB.timestamp >= start_str,
                PrismaLogDB.timestamp <= end_str
            )

            if project_id:
                query = query.filter_by(project_id=project_id)

            db_models = query.all()
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al buscar logs por fecha: {str(e)}", e)

    async def get_summary(self, project_id: str) -> dict:
        """
        Obtiene un resumen del flujo PRISMA para un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario con el resumen
        """
        try:
            from sqlalchemy import func
            from infrastructure.adapters.persistence.models.document_db import DocumentDB

            # Contar documentos por estado
            status_counts = (
                self._session.query(
                    DocumentDB.status,
                    func.count(DocumentDB.id)
                )
                .filter_by(project_id=project_id)
                .group_by(DocumentDB.status)
                .all()
            )

            by_status = {status: count for status, count in status_counts}

            # Obtener plataformas unicas
            platforms = (
                self._session.query(distinct(PrismaLogDB.platform))
                .filter_by(project_id=project_id)
                .all()
            )

            total_identified = (
                self._session.query(func.sum(PrismaLogDB.records_identified))
                .filter_by(project_id=project_id)
                .scalar() or 0
            )

            return {
                "total_identified": total_identified,
                "total_included": by_status.get("included", 0),
                "total_excluded": sum(v for k, v in by_status.items() if k.startswith("excluded_")),
                "by_status": by_status,
                "platforms": [p[0] for p in platforms if p[0]],
            }
        except Exception as e:
            raise RepositoryError(f"Error al obtener resumen: {str(e)}", e)

    async def delete(self, log_id: int) -> bool:
        """
        Elimina un log por su ID.

        Args:
            log_id: ID del log a eliminar

        Returns:
            True si se elimino, False si no existia
        """
        try:
            db_model = self._session.query(PrismaLogDB).filter_by(id=log_id).first()

            if not db_model:
                return False

            self._session.delete(db_model)
            self._session.commit()
            return True
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al eliminar log: {str(e)}", e)

    async def get_platforms(self, project_id: str) -> List[str]:
        """
        Obtiene las plataformas de origen de un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Lista de nombres de plataformas
        """
        try:
            results = (
                self._session.query(distinct(PrismaLogDB.platform))
                .filter_by(project_id=project_id)
                .all()
            )
            return sorted([r[0] for r in results if r[0]])
        except Exception as e:
            raise RepositoryError(f"Error al obtener plataformas: {str(e)}", e)