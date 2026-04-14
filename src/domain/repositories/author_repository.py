"""
Author Repository Interface - Dominio de BiblioAnalyzer

Interface (puerto) que define el contrato para consultas de autores.
A diferencia de Document y PrismaLog, Author es una entidad derivada
que no se persiste directamente, sino que se construye a partir
de los documentos.

Regla hexagonal: El dominio define la interfaz, infrastructure la implementa.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

from domain.entities.author import Author


class IAuthorRepository(ABC):
    """
    Interface del repositorio de autores.

    Los autores son entidades derivadas de los documentos.
    Este repositorio proporciona consultas especializadas
    para estadisticas y redes de coautoria.

    Metodos:
        find_by_project: Obtiene autores de un proyecto
        find_top_authors: Obtiene los autores mas productivos
        get_author_metrics: Obtiene metricas de un autor especifico
        get_author_documents: Obtiene documentos de un autor
        get_coauthorship_network: Construye red de coautoria
    """

    @abstractmethod
    async def find_by_project(
        self,
        project_id: str,
        limit: int = 1000
    ) -> List[Author]:
        """
        Obtiene todos los autores de un proyecto.

        Args:
            project_id: ID del proyecto
            limit: Numero maximo de autores a retornar

        Returns:
            Lista de entidades Author con sus estadisticas
        """
        pass

    @abstractmethod
    async def find_top_authors(
        self,
        project_id: str,
        top_n: int = 20,
        metric: str = "documents"
    ) -> List[Author]:
        """
        Obtiene los autores mas destacados segun una metrica.

        Args:
            project_id: ID del proyecto
            top_n: Numero de autores a retornar
            metric: Metrica de ordenamiento:
                   - "documents": numero de publicaciones
                   - "citations": citas totales
                   - "h_index": indice H

        Returns:
            Lista de entidades Author ordenadas por la metrica
        """
        pass

    @abstractmethod
    async def get_author_metrics(
        self,
        project_id: str,
        author_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        Obtiene metricas detalladas de un autor especifico.

        Args:
            project_id: ID del proyecto
            author_name: Nombre del autor (normalizado o exacto)

        Returns:
            Diccionario con metricas del autor:
            {
                "name": str,
                "documents": int,
                "total_citations": int,
                "h_index": int,
                "g_index": int,
                "first_year": int,
                "last_year": int,
                "coauthors": List[str]
            }
            None si el autor no se encuentra
        """
        pass

    @abstractmethod
    async def get_author_documents(
        self,
        project_id: str,
        author_name: str,
        status: str = "included"
    ) -> List[str]:
        """
        Obtiene los IDs de documentos de un autor.

        Args:
            project_id: ID del proyecto
            author_name: Nombre del autor
            status: Estado de los documentos (default: "included")

        Returns:
            Lista de IDs de documentos
        """
        pass

    @abstractmethod
    async def get_coauthors(
        self,
        project_id: str,
        author_name: str
    ) -> List[Dict[str, Any]]:
        """
        Obtiene los coautores de un autor.

        Args:
            project_id: ID del proyecto
            author_name: Nombre del autor

        Returns:
            Lista de diccionarios con coautores:
            [
                {"name": str, "collaborations": int},
                ...
            ]
        """
        pass

    @abstractmethod
    async def search_authors(
        self,
        project_id: str,
        query: str,
        limit: int = 50
    ) -> List[Author]:
        """
        Busca autores por nombre (busqueda parcial).

        Args:
            project_id: ID del proyecto
            query: Texto de busqueda
            limit: Numero maximo de resultados

        Returns:
            Lista de entidades Author que coinciden
        """
        pass

    @abstractmethod
    async def count_by_author(
        self,
        project_id: str
    ) -> Dict[str, int]:
        """
        Cuenta documentos por autor en un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario {nombre_autor: numero_documentos}
        """
        pass