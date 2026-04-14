"""
Dependency Injection Container - Infrastructure Layer

Contenedor de dependencias para inyeccion.
Define como se crean e inyectan los repositorios y casos de uso.
"""
from typing import Callable, TypeVar, Type, Any
from dataclasses import dataclass
from functools import lru_cache

T = TypeVar("T")


@dataclass
class Container:
    """
    Contenedor de dependencias simple.

    Implementa el patron Service Locator para resolver
    dependencias en tiempo de ejecucion.
    """
    _instances: dict = None
    _factories: dict = None

    def __post_init__(self):
        self._instances = {}
        self._factories = {}

    def register_instance(self, interface: Type[T], instance: T) -> None:
        """
        Registra una instancia singleton.

        Args:
            interface: Tipo de la interfaz
            instance: Instancia a registrar
        """
        self._instances[interface] = instance

    def register_factory(
        self,
        interface: Type[T],
        factory: Callable[[], T]
    ) -> None:
        """
        Registra una factory para crear instancias.

        Args:
            interface: Tipo de la interfaz
            factory: Funcion que crea la instancia
        """
        self._factories[interface] = factory

    def resolve(self, interface: Type[T]) -> T:
        """
        Resuelve una dependencia.

        Args:
            interface: Tipo de la interfaz a resolver

        Returns:
            Instancia registrada o creada

        Raises:
            KeyError: Si la dependencia no esta registrada
        """
        # Primero buscar instancia singleton
        if interface in self._instances:
            return self._instances[interface]

        # Luego buscar factory
        if interface in self._factories:
            return self._factories[interface]()

        raise KeyError(f"Dependencia no registrada: {interface}")


# Contenedor global
_container: Container = None


def get_container() -> Container:
    """
    Obtiene o crea el contenedor global.

    Returns:
        Contenedor de dependencias
    """
    global _container

    if _container is None:
        _container = Container()
        _configure_container(_container)

    return _container


def _configure_container(container: Container) -> None:
    """
    Configura el contenedor con las dependencias de la aplicacion.

    Args:
        container: Contenedor a configurar
    """
    from domain.repositories.document_repository import IDocumentRepository
    from domain.repositories.prisma_log_repository import IPrismaLogRepository
    from infrastructure.adapters.persistence.sqlalchemy_document_repository import SqlAlchemyDocumentRepository
    from infrastructure.adapters.persistence.sqlalchemy_prisma_log_repository import SqlAlchemyPrismaLogRepository

    def get_document_repository():
        from .database import get_db_session
        with get_db_session() as session:
            return SqlAlchemyDocumentRepository(session)

    def get_prisma_log_repository():
        from .database import get_db_session
        with get_db_session() as session:
            return SqlAlchemyPrismaLogRepository(session)

    container.register_factory(IDocumentRepository, get_document_repository)
    container.register_factory(IPrismaLogRepository, get_prisma_log_repository)


def reset_container() -> None:
    """
    Reinicia el contenedor global.

    Util para tests que necesitan un contenedor limpio.
    """
    global _container
    _container = None


# ─── Funciones de acceso directo ────────────────────────────────────────────

def get_document_repository():
    """Resuelve el repositorio de documentos desde el contenedor."""
    from domain.repositories.document_repository import IDocumentRepository
    return get_container().resolve(IDocumentRepository)


def get_prisma_log_repository():
    """Resuelve el repositorio de logs PRISMA desde el contenedor."""
    from domain.repositories.prisma_log_repository import IPrismaLogRepository
    return get_container().resolve(IPrismaLogRepository)


def get_file_reader_adapter():
    """Retorna una instancia del adaptador de lectura de archivos."""
    from infrastructure.adapters.file_readers import FileReaderAdapter
    return FileReaderAdapter()