"""
Dependency Injection Configuration - Infrastructure Layer

Configuracion de inyeccion de dependencias para BiblioAnalyzer.
Define como se crean y se inyectan las dependencias.
"""
from dataclasses import dataclass
from typing import Optional
import os


@dataclass
class DatabaseConfig:
    """Configuracion de la base de datos."""
    url: str = "sqlite:///./biblioanalyzer.db"
    pool_size: int = 5
    echo: bool = False


@dataclass
class AppConfig:
    """Configuracion de la aplicacion."""
    database: DatabaseConfig = None
    debug: bool = False
    environment: str = "development"

    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig()


def get_config() -> AppConfig:
    """
    Obtiene la configuracion de la aplicacion desde variables de entorno.

    Returns:
        AppConfig con la configuracion
    """
    db_url = os.getenv("DATABASE_URL", "sqlite:///./biblioanalyzer.db")
    debug = os.getenv("DEBUG", "false").lower() == "true"
    environment = os.getenv("ENVIRONMENT", "development")

    return AppConfig(
        database=DatabaseConfig(url=db_url),
        debug=debug,
        environment=environment,
    )