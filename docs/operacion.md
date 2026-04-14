# Guía de Operación — BiblioAnalyzer v3.0

## Requisitos

- Python 3.10+
- Entorno virtual con dependencias instaladas

```bash
pip install -r requirements.txt
```

---

## Iniciar la aplicación

### 1. Backend (FastAPI)

```bash
uvicorn app.main:app --reload
```

API disponible en: `http://127.0.0.1:8000`  
Documentación interactiva: `http://127.0.0.1:8000/docs`

### 2. Frontend (Streamlit)

```bash
streamlit run visualizations/streamlit_app.py
```

Interfaz disponible en: `http://localhost:8501`

> Ambos procesos deben estar corriendo simultáneamente.

---

## Ejecutar los tests

```bash
# Suite completa
python -m pytest tests/

# Solo unitarios
python -m pytest tests/domain/ tests/infrastructure/

# Solo integración
python -m pytest tests/integration/

# Con reporte de cobertura
python -m pytest tests/ --cov=src --cov-report=term-missing
```

> Requiere `pytest` y `pytest-asyncio`. Instalar con `pip install pytest pytest-asyncio`.

---

## Estructura de la aplicación

```
biblioanalyzer/
├── app/
│   └── main.py                  # Enrutador HTTP (FastAPI)
├── src/
│   ├── domain/                  # Lógica de negocio pura
│   │   ├── entities/            # Document, Author, PrismaLog
│   │   ├── value_objects/       # DOI, DocumentStatus
│   │   ├── repositories/        # Interfaces (puertos)
│   │   └── services/            # BibliometricCalculator, NetworkBuilder, etc.
│   ├── application/
│   │   └── use_cases/           # ImportDocuments, ProcessPrisma, AnalyzeCorpus
│   ├── infrastructure/
│   │   ├── adapters/
│   │   │   ├── file_readers/    # FileReaderAdapter (CSV, RIS, BibTeX)
│   │   │   └── persistence/     # SqlAlchemy repositories + modelos ORM
│   │   └── config/              # database.py, dependency_injection.py
│   └── shared/kernel/           # Result<T,E>, errores de dominio
├── visualizations/
│   └── streamlit_app.py         # Frontend
├── tests/
│   ├── domain/                  # Tests unitarios del dominio
│   ├── infrastructure/          # Tests de adaptadores
│   └── integration/             # Tests de flujo completo con SQLite
├── conftest.py                  # Configuración pytest (agrega src/ al path)
└── pytest.ini                   # Configuración de pytest
```

---

## Flujo PRISMA — Endpoints

| Orden | Endpoint | Método | Descripción |
|-------|----------|--------|-------------|
| 1 | `/import` | POST | Importar archivo (CSV, RIS, BibTeX) |
| 2 | `/prisma/filter/year` | POST | Excluir por rango de años |
| 3 | `/prisma/process` | POST | Deduplicación automática |
| 4 | `/prisma/filter/keywords` | POST | Excluir por palabras clave |
| 5 | `/prisma/documents` | GET | Listar documentos para cribado manual |
| 5 | `/prisma/filter/manual` | POST | Incluir/excluir documento individual |
| — | `/prisma` | GET | Resumen del flujo PRISMA |

### Estados de documentos

| Estado | Significado |
|--------|-------------|
| `raw` | Importado, pendiente de cribado |
| `included` | Aprobado para análisis |
| `excluded_year` | Excluido por año fuera de rango |
| `excluded_duplicate` | Excluido por duplicación |
| `excluded_title_key` | Excluido por palabras clave |
| `excluded_abstract` | Excluido tras revisión de abstract |
| `excluded_fulltext` | Excluido tras revisión de texto completo |

---

## Endpoints de Análisis

| Endpoint | Descripción |
|----------|-------------|
| `GET /analysis?project_id=X` | Análisis bibliométrico completo |
| `GET /analysis/authors?project_id=X` | H-index y citas por autor |
| `GET /network?project_id=X` | Red de coautoría |
| `GET /network/keywords?project_id=X` | Red de co-ocurrencia de keywords |
| `GET /network/copapers?project_id=X` | Bibliographic coupling |
| `GET /nlp/clusters?project_id=X` | Clustering temático (K-Means) |

> Todos los análisis trabajan exclusivamente sobre documentos con estado `included`.

---

## Variables de entorno

| Variable | Default | Descripción |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./biblioanalyzer.db` | URL de conexión a la BD |
| `DEBUG` | `false` | Activa logs de SQL |
| `ENVIRONMENT` | `development` | Entorno de ejecución |

---

## Base de datos

La aplicación usa SQLite por defecto. El archivo `biblioanalyzer.db` se crea automáticamente en la raíz del proyecto al iniciar el backend.

Para usar PostgreSQL:

```bash
export DATABASE_URL=postgresql://user:password@host:5432/biblioanalyzer
```

---

## Bugs corregidos — v3.0

| Componente | Bug |
|------------|-----|
| `document_status.py` | `set` mutable en frozen dataclass — incompatible con Python 3.14 |
| `network_service.py` | `SyntaxError` por paréntesis sobrante en línea 91 |
| `infrastructure/adapters/__init__.py` | Repositorios SQLAlchemy no exportados |
| `infrastructure/__init__.py` | Import incorrecto de `Container` |
| `import_documents.py` | `bulk_insert(df=df)` — nombre incorrecto del parámetro |
| `app/main.py` | Llamada a `get_logs_by_project()` inexistente → corregido a `find_by_project()` |
