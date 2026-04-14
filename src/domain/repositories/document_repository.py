"""
Document Repository Interface - Dominio de BiblioAnalyzer

Interface (puerto) que define el contrato para la persistencia de documentos.
Esta interfaz pertenece al dominio y define QUE operaciones son posibles,
no COMO se implementan.

Regla hexagonal: El dominio define la interfaz, infrastructure la implementa.
Las implementaciones van en infrastructure/adapters/persistence/.

NOTA: Esta interfaz NO debe importar pandas ni otras dependencias externas.
El metodo bulk_insert acepta datos genericos, y es responsabilidad del adaptador
convertir desde DataFrames u otros formatos.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Protocol, Dict, Any

# Importacion diferida para evitar dependencias circulares
from domain.entities.document import Document


class IDocumentRepository(ABC):
    """
    Interface del repositorio de documentos.

    Define las operaciones de persistencia para la entidad Document.
    Esta interfaz sigue el patron Repository de Domain-Driven Design
    y actua como un puerto en la arquitectura hexagonal.

    Metodos:
        save: Persiste un documento individual
        save_all: Persiste multiples documentos
        find_by_id: Busca un documento por su ID
        find_by_project: Busca documentos por proyecto
        find_by_status: Busca documentos por estado PRISMA
        find_all: Obtiene todos los documentos
        update: Actualiza un documento existente
        update_status: Actualiza solo el estado de un documento
        delete: Elimina un documento
        count_by_status: Cuenta documentos por estado
        bulk_insert: Insercion masiva desde DataFrame
    """

    @abstractmethod
    async def save(self, document: Document) -> None:
        """
        Persiste un documento individual.

        Args:
            document: Entidad Document a persistir

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    async def find_by_id(self, document_id: str) -> Optional[Document]:
        """
        Busca un documento por su identificador unico.

        Args:
            document_id: ID del documento a buscar

        Returns:
            Entidad Document si existe, None si no se encuentra
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    async def find_all(self, limit: int = 10000) -> List[Document]:
        """
        Obtiene todos los documentos.

        Args:
            limit: Numero maximo de documentos a retornar

        Returns:
            Lista de entidades Document
        """
        pass

    @abstractmethod
    async def update(self, document: Document) -> None:
        """
        Actualiza un documento existente.

        Args:
            document: Entidad Document con los datos actualizados

        Raises:
            NotFoundError: Si el documento no existe
            RepositoryError: Si ocurre un error de persistencia
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    async def delete(self, document_id: str) -> bool:
        """
        Elimina un documento por su ID.

        Args:
            document_id: ID del documento a eliminar

        Returns:
            True si se elimino, False si no existia
        """
        pass

    @abstractmethod
    async def count_by_status(self, project_id: str) -> dict:
        """
        Cuenta documentos por estado PRISMA en un proyecto.

        Args:
            project_id: ID del proyecto

        Returns:
            Diccionario con el conteo por estado:
            {"raw": 10, "included": 5, "excluded_duplicate": 3, ...}
        """
        pass

    @abstractmethod
    async def bulk_insert(
        self,
        documents: List[Dict[str, Any]],
        project_id: str,
        status: str = "raw"
    ) -> int:
        """
        Inserta documentos de forma masiva desde una lista de diccionarios.

        Este metodo esta optimizado para inserciones de alto volumen.
        El adaptador de infrastructure puede aceptar DataFrames u otros
        formatos, convirtiendolos a esta estructura.

        Args:
            documents: Lista de diccionarios con los datos de documentos
            project_id: ID del proyecto
            status: Estado inicial de los documentos

        Returns:
            Numero de documentos insertados

        Raises:
            RepositoryError: Si ocurre un error de persistencia
        """
        pass

    @abstractmethod
    async def get_projects(self) -> List[str]:
        """
        Obtiene la lista de proyectos existentes.

        Returns:
            Lista de IDs de proyectos
        """
        pass


class IRepository(Protocol):
    """
    Protocolo base para todos los repositorios.

    Define la interfaz comun que deben implementar todos los
    adaptadores de persistencia.
    """

    @abstractmethod
    async def connect(self) -> None:
        """Establece la conexion con el almacenamiento."""
        ...

    @abstractmethod
    async def disconnect(self) -> None:
        """Cierra la conexion con el almacenamiento."""
        ...

    @abstractmethod
    async def is_connected(self) -> bool:
        """Verifica si la conexion esta activa."""
        ...