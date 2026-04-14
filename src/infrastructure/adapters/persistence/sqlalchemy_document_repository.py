"""
SQLAlchemy Document Repository - Infrastructure Layer

Implementacion del repositorio de documentos usando SQLAlchemy.
Este adaptador implementa la interfaz IDocumentRepository del dominio.

Regla hexagonal: Este codigo pertenece a infrastructure e implementa
la interfaz definida en domain/repositories/document_repository.py
"""
import uuid
from typing import List, Optional
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from domain.repositories.document_repository import IDocumentRepository
from domain.entities.document import Document
from infrastructure.adapters.persistence.models.document_db import DocumentDB
from shared.kernel.errors import RepositoryError, NotFoundError


class SqlAlchemyDocumentRepository(IDocumentRepository):
    """
    Implementacion de IDocumentRepository usando SQLAlchemy.

    Este adaptador traduce entre las entidades del dominio (Document)
    y los modelos ORM (DocumentDB), manejando toda la logica
    de persistencia de forma transparente para el dominio.
    """

    def __init__(self, session: Session):
        """
        Inicializa el repositorio con una sesion de SQLAlchemy.

        Args:
            session: Sesion de SQLAlchemy para operaciones de BD
        """
        self._session = session

    async def save(self, document: Document) -> None:
        """
        Persiste un documento individual.

        Args:
            document: Entidad Document a persistir

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        try:
            db_model = DocumentDB.from_entity(document)
            self._session.add(db_model)
            self._session.commit()
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al guardar documento: {str(e)}", e)

    async def save_all(self, documents: List[Document]) -> int:
        """
        Persiste multiples documentos.

        Args:
            documents: Lista de entidades Document a persistir

        Returns:
            Numero de documentos persistidos

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        try:
            db_models = [DocumentDB.from_entity(doc) for doc in documents]
            self._session.add_all(db_models)
            self._session.commit()
            return len(db_models)
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al guardar documentos: {str(e)}", e)

    async def find_by_id(self, document_id: str) -> Optional[Document]:
        """
        Busca un documento por su identificador unico.

        Args:
            document_id: ID del documento a buscar

        Returns:
            Entidad Document si existe, None si no se encuentra
        """
        try:
            db_model = self._session.query(DocumentDB).filter_by(id=document_id).first()
            return db_model.to_entity() if db_model else None
        except Exception as e:
            raise RepositoryError(f"Error al buscar documento: {str(e)}", e)

    async def find_by_project(
        self,
        project_id: str,
        status: Optional[str] = None,
        limit: int = 1000
    ) -> List[Document]:
        """
        Busca documentos por proyecto, opcionalmente filtrados por estado.

        Args:
            project_id: ID del proyecto
            status: Estado PRISMA opcional para filtrar
            limit: Numero maximo de documentos a retornar

        Returns:
            Lista de entidades Document
        """
        try:
            query = self._session.query(DocumentDB).filter_by(project_id=project_id)

            if status:
                query = query.filter_by(status=status)

            db_models = query.limit(limit).all()
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al buscar documentos: {str(e)}", e)

    async def find_by_status(
        self,
        status: str,
        limit: int = 1000
    ) -> List[Document]:
        """
        Busca documentos por estado PRISMA.

        Args:
            status: Estado PRISMA (raw, included, excluded_*, etc.)
            limit: Numero maximo de documentos a retornar

        Returns:
            Lista de entidades Document
        """
        try:
            db_models = self._session.query(DocumentDB).filter_by(status=status).limit(limit).all()
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al buscar documentos: {str(e)}", e)

    async def find_all(self, limit: int = 10000) -> List[Document]:
        """
        Obtiene todos los documentos.

        Args:
            limit: Numero maximo de documentos a retornar

        Returns:
            Lista de entidades Document
        """
        try:
            db_models = self._session.query(DocumentDB).limit(limit).all()
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al obtener documentos: {str(e)}", e)

    async def update(self, document: Document) -> None:
        """
        Actualiza un documento existente.

        Args:
            document: Entidad Document con los datos actualizados

        Raises:
            NotFoundError: Si el documento no existe
            RepositoryError: Si ocurre un error de persistencia
        """
        try:
            db_model = self._session.query(DocumentDB).filter_by(id=document.id).first()

            if not db_model:
                raise NotFoundError("Document", document.id)

            # Actualizar campos
            db_model.title = document.title
            db_model.abstract = document.abstract
            db_model.authors = document.authors
            db_model.institution = document.institution
            db_model.country = document.country
            db_model.year = document.year
            db_model.journal = document.journal
            db_model.doi = document.doi
            db_model.url = document.url
            db_model.keywords = document.keywords
            db_model.citations = document.citations
            db_model.source = document.source
            db_model.status = document.status

            self._session.commit()
        except NotFoundError:
            raise
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al actualizar documento: {str(e)}", e)

    async def update_status(
        self,
        document_id: str,
        new_status: str
    ) -> bool:
        """
        Actualiza solo el estado PRISMA de un documento.

        Este metodo es mas eficiente que update() cuando solo se
        necesita cambiar el estado.

        Args:
            document_id: ID del documento
            new_status: Nuevo estado PRISMA

        Returns:
            True si se actualizo, False si no se encontro el documento
        """
        try:
            db_model = self._session.query(DocumentDB).filter_by(id=document_id).first()

            if not db_model:
                return False

            db_model.status = new_status
            self._session.commit()
            return True
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al actualizar estado: {str(e)}", e)

    async def delete(self, document_id: str) -> bool:
        """
        Elimina un documento por su ID.

        Args:
            document_id: ID del documento a eliminar

        Returns:
            True si se elimino, False si no existia
        """
        try:
            db_model = self._session.query(DocumentDB).filter_by(id=document_id).first()

            if not db_model:
                return False

            self._session.delete(db_model)
            self._session.commit()
            return True
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al eliminar documento: {str(e)}", e)

    async def count_by_status(self, project_id: str) -> dict:
        """
        Cuenta documentos por estado PRISMA en un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario con el conteo por estado
        """
        try:
            from sqlalchemy import func

            results = self._session.query(
                DocumentDB.status,
                func.count(DocumentDB.id)
            ).filter_by(project_id=project_id).group_by(DocumentDB.status).all()

            return {status: count for status, count in results}
        except Exception as e:
            raise RepositoryError(f"Error al contar documentos: {str(e)}", e)

    async def bulk_insert(
        self,
        documents,
        project_id: str,
        status: str = "raw"
    ) -> int:
        """
        Inserta documentos de forma masiva desde un DataFrame o lista de diccionarios.

        Este metodo esta optimizado para inserciones de alto volumen.
        Acepta tanto pandas.DataFrame como List[Dict[str, Any]] para
        mantener compatibilidad con el codigo existente.

        Args:
            documents: DataFrame o lista de diccionarios con los documentos
            project_id: ID del proyecto
            status: Estado inicial de los documentos

        Returns:
            Numero de documentos insertados

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        import pandas as pd

        # Convertir a DataFrame si es una lista de diccionarios
        if isinstance(documents, list):
            df = pd.DataFrame(documents)
        else:
            df = documents

        if df.empty:
            return 0

        try:
            import json

            # Preparar DataFrame para insercion
            df_sql = df.copy()

            # Asegurar que existe columna id
            if 'id' not in df_sql.columns:
                df_sql['id'] = [str(uuid.uuid4()) for _ in range(len(df_sql))]
            else:
                # Llenar IDs nulos
                mask_null_id = df_sql['id'].isna() | (df_sql['id'] == '')
                if mask_null_id.any():
                    df_sql.loc[mask_null_id, 'id'] = [str(uuid.uuid4()) for _ in range(mask_null_id.sum())]

            df_sql['project_id'] = project_id
            df_sql['status'] = status

            # Convertir listas a JSON
            if 'authors' in df_sql.columns:
                df_sql['authors_json'] = df_sql['authors'].apply(
                    lambda x: json.dumps(x) if isinstance(x, list) else '[]'
                )
            else:
                df_sql['authors_json'] = '[]'

            if 'keywords' in df_sql.columns:
                df_sql['keywords_json'] = df_sql['keywords'].apply(
                    lambda x: json.dumps(x) if isinstance(x, list) else '[]'
                )
            else:
                df_sql['keywords_json'] = '[]'

            # Llenar columnas faltantes
            for col in ['title', 'abstract', 'institution', 'country', 'journal', 'doi', 'url', 'source']:
                if col not in df_sql.columns:
                    df_sql[col] = ''

            for col in ['year', 'citations']:
                if col not in df_sql.columns:
                    df_sql[col] = 0

            # Seleccionar columnas del modelo
            columns_to_keep = [
                'id', 'project_id', 'status', 'title', 'abstract',
                'authors_json', 'institution', 'country', 'year',
                'journal', 'doi', 'url', 'keywords_json', 'citations', 'source'
            ]
            df_sql = df_sql[[col for col in df_sql.columns if col in columns_to_keep]]

            # Insertar usando SQLAlchemy engine
            from sqlalchemy import create_engine
            from infrastructure.adapters.persistence.models.document_db import Base

            # Obtener engine de la sesion
            engine = self._session.get_bind()

            # Insertar usando pandas to_sql
            df_sql.to_sql(
                'documents',
                con=engine,
                if_exists='append',
                index=False
            )

            return len(df_sql)

        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error en insercion masiva: {str(e)}", e)

    async def get_sources_summary(self, project_id: str) -> List[dict]:
        """
        Devuelve un resumen de las bases de datos importadas en un proyecto,
        con el conteo de documentos por estado.

        Returns:
            Lista de dicts: {source, total, raw, included, excluded_*}
        """
        try:
            from sqlalchemy import func
            rows = (
                self._session.query(
                    DocumentDB.source,
                    DocumentDB.status,
                    func.count(DocumentDB.id).label("count"),
                )
                .filter_by(project_id=project_id)
                .group_by(DocumentDB.source, DocumentDB.status)
                .all()
            )
            summary: dict = {}
            for source, status, count in rows:
                if source not in summary:
                    summary[source] = {"source": source, "total": 0}
                summary[source]["total"] += count
                summary[source][status] = count
            return list(summary.values())
        except Exception as e:
            raise RepositoryError(f"Error al obtener resumen de fuentes: {str(e)}", e)

    async def delete_by_source(self, project_id: str, source: str) -> int:
        """Elimina todos los documentos de una fuente/plataforma en el proyecto."""
        try:
            deleted = (
                self._session.query(DocumentDB)
                .filter_by(project_id=project_id, source=source)
                .delete(synchronize_session=False)
            )
            self._session.commit()
            return deleted
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al eliminar por fuente: {str(e)}", e)

    async def exclude_by_source(self, project_id: str, sources_to_exclude: List[str]) -> int:
        """
        Marca como 'excluded_source' todos los documentos en 'raw'
        cuya fuente esté en sources_to_exclude.
        """
        try:
            from sqlalchemy import update
            updated = (
                self._session.query(DocumentDB)
                .filter(
                    DocumentDB.project_id == project_id,
                    DocumentDB.status == "raw",
                    DocumentDB.source.in_(sources_to_exclude),
                )
                .update({"status": "excluded_source"}, synchronize_session=False)
            )
            self._session.commit()
            return updated
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al excluir por fuente: {str(e)}", e)

    async def restore_source(self, project_id: str, source: str) -> int:
        """
        Restaura a 'raw' los documentos de una fuente que estaban 'excluded_source'.
        """
        try:
            updated = (
                self._session.query(DocumentDB)
                .filter_by(project_id=project_id, source=source, status="excluded_source")
                .update({"status": "raw"}, synchronize_session=False)
            )
            self._session.commit()
            return updated
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al restaurar fuente: {str(e)}", e)

    async def get_all_sources_summary(self) -> List[dict]:
        """
        Devuelve todas las fuentes importadas en TODOS los proyectos,
        con conteo de documentos. Útil para reutilizar bases entre proyectos.
        """
        try:
            from sqlalchemy import func
            rows = (
                self._session.query(
                    DocumentDB.project_id,
                    DocumentDB.source,
                    func.count(DocumentDB.id).label("count"),
                )
                .group_by(DocumentDB.project_id, DocumentDB.source)
                .all()
            )
            summary: dict = {}
            for project_id, source, count in rows:
                key = f"{project_id}||{source}"
                if key not in summary:
                    summary[key] = {"project_id": project_id, "source": source, "total": count}
                else:
                    summary[key]["total"] += count
            return list(summary.values())
        except Exception as e:
            raise RepositoryError(f"Error al obtener todas las fuentes: {str(e)}", e)

    async def copy_source_to_project(
        self, from_project: str, source: str, to_project: str
    ) -> int:
        """
        Copia todos los documentos de una fuente de un proyecto a otro.
        Cada copia recibe un nuevo UUID y status='raw', manteniendo
        los datos bibliográficos originales intactos.
        """
        try:
            originals = (
                self._session.query(DocumentDB)
                .filter_by(project_id=from_project, source=source)
                .all()
            )
            if not originals:
                return 0

            copies = []
            for orig in originals:
                copy = DocumentDB(
                    id=str(uuid.uuid4()),
                    project_id=to_project,
                    status="raw",
                    title=orig.title,
                    abstract=orig.abstract,
                    authors_json=orig.authors_json,
                    institution=orig.institution,
                    country=orig.country,
                    year=orig.year,
                    journal=orig.journal,
                    doi=orig.doi,
                    url=orig.url,
                    keywords_json=orig.keywords_json,
                    citations=orig.citations,
                    source=orig.source,
                )
                copies.append(copy)

            self._session.add_all(copies)
            self._session.commit()
            return len(copies)
        except Exception as e:
            self._session.rollback()
            raise RepositoryError(f"Error al copiar fuente: {str(e)}", e)

    async def find_by_project_any_status(
        self, project_id: str, limit: int = 5000
    ) -> List[Document]:
        """Devuelve todos los documentos del proyecto sin filtrar por estado."""
        try:
            db_models = (
                self._session.query(DocumentDB)
                .filter_by(project_id=project_id)
                .limit(limit)
                .all()
            )
            return [db.to_entity() for db in db_models]
        except Exception as e:
            raise RepositoryError(f"Error al buscar documentos: {str(e)}", e)

    async def get_projects(self) -> List[str]:
        """
        Obtiene la lista de proyectos existentes.

        Returns:
            Lista de IDs de proyectos
        """
        try:
            from sqlalchemy import distinct

            results = self._session.query(distinct(DocumentDB.project_id)).all()
            return sorted([r[0] for r in results if r[0]])
        except Exception as e:
            raise RepositoryError(f"Error al obtener proyectos: {str(e)}", e)