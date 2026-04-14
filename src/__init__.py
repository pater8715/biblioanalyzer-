"""
BiblioAnalyzer - Arquitectura Hexagonal

Estructura del proyecto siguiendo principios de Clean Architecture:

├── domain/                    # CAPA NUCLEO (sin dependencias externas)
│   ├── entities/             # Entidades puras del dominio
│   ├── value_objects/        # Objetos de valor inmutables
│   ├── repositories/         # Interfaces (puertos) de repositorios
│   └── services/             # Logica de dominio pura
│
├── application/              # CAPA DE APLICACION
│   ├── use_cases/            # Casos de uso
│   ├── dto/                  # Data Transfer Objects
│   └── services/             # Servicios de aplicacion
│
├── infrastructure/           # CAPA DE INFRAESTRUCTURA
│   ├── adapters/
│   │   ├── persistence/      # Adaptadores de persistencia (SQLAlchemy)
│   │   ├── api/              # Adaptadores HTTP (FastAPI)
│   │   └── file_readers/     # Lectores de archivos (CSV, RIS, BibTeX)
│   └── config/               # Configuracion e inyeccion de dependencias
│
└── shared/                   # CODIGO COMPARTIDO
    ├── kernel/               # Tipos base y errores
    └── utils/                # Utilidades genericas

Principios hexagonales:
1. El dominio NO importa nada de infrastructure
2. Las interfaces estan en domain/repositories/
3. Las implementaciones estan en infrastructure/adapters/
4. La inyeccion de dependencias conecta todo

Para usar:
    from src.domain.entities import Document
    from src.domain.repositories import IDocumentRepository
    from src.infrastructure.adapters.persistence import SqlAlchemyDocumentRepository
"""

__version__ = "2.2.0"

# Exportar entidades principales del dominio
from .domain.entities import Document, Author, PrismaLog
from .domain.value_objects import DOI, DocumentStatus

# Exportar interfaces de repositorios
from .domain.repositories import (
    IDocumentRepository,
    IPrismaLogRepository,
    IAuthorRepository,
)

# Exportar errores
from .shared.kernel import (
    BiblioAnalyzerError,
    RepositoryError,
    NotFoundError,
    ValidationError,
)

__all__ = [
    # Version
    "__version__",
    # Entities
    "Document",
    "Author",
    "PrismaLog",
    # Value Objects
    "DOI",
    "DocumentStatus",
    # Repository Interfaces
    "IDocumentRepository",
    "IPrismaLogRepository",
    "IAuthorRepository",
    # Errors
    "BiblioAnalyzerError",
    "RepositoryError",
    "NotFoundError",
    "ValidationError",
]