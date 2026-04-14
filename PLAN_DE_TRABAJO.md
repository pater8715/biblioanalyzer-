📋 Plan de Trabajo - Proyecto BiblioAnalyzer

## Resumen de Arquitectura

Este proyecto ha sido migrado a una **arquitectura hexagonal (Clean Architecture)** con las siguientes capas:

```
src/
├── domain/           # Núcleo sin dependencias externas
├── application/      # Casos de uso y DTOs
├── infrastructure/   # Adaptadores y configuración
└── shared/          # Utilidades compartidas
```

---

## Fase 1: Auditoría de Infraestructura ✅ COMPLETADA

**Entrega**: `audit_report.md`

### Hallazgos Principales
- Estructura mezclada en `app/`
- `main.py` mezclaba presentación con lógica de negocio
- Dependencias invertidas (domain importando infrastructure)
- Ausencia de interfaces/repositorios abstractos

---

## Fase 2: Diseño de Arquitectura ✅ COMPLETADA

**Entregas**:
- Estructura de directorios hexagonal
- Entidades del dominio puras
- Value Objects inmutables
- Interfaces de repositorios (puertos)
- Adaptadores de persistencia SQLAlchemy

### Componentes Creados

| Capa | Componente | Archivo |
|------|------------|---------|
| Domain | Document Entity | `domain/entities/document.py` |
| Domain | Author Entity | `domain/entities/author.py` |
| Domain | PrismaLog Entity | `domain/entities/prisma_log.py` |
| Domain | DOI Value Object | `domain/value_objects/doi.py` |
| Domain | DocumentStatus | `domain/value_objects/document_status.py` |
| Domain | IDocumentRepository | `domain/repositories/document_repository.py` |
| Domain | IPrismaLogRepository | `domain/repositories/prisma_log_repository.py` |
| Domain | IAuthorRepository | `domain/repositories/author_repository.py` |
| Infrastructure | SqlAlchemyDocumentRepository | `infrastructure/adapters/persistence/` |
| Infrastructure | DocumentDB Model | `infrastructure/adapters/persistence/models/` |
| Shared | Result<T, E> | `shared/kernel/result.py` |
| Shared | Domain Errors | `shared/kernel/errors.py` |

---

## Fase 3: Implementación y Migración ✅ COMPLETADA

### Servicios de Dominio Migrados ✅

| Servicio Original | Nueva Ubicación | Estado |
|-------------------|-----------------|--------|
| `app/services/bibliometric.py` | `domain/services/bibliometric_service.py` | ✅ Migrado |
| `app/services/network.py` | `domain/services/network_service.py` | ✅ Migrado |
| `app/services/normalizer.py` | `domain/services/normalizer_service.py` | ✅ Migrado |
| `app/services/deduplicator.py` | `domain/services/deduplicator_service.py` | ✅ Migrado |
| `app/services/nlp_classifier.py` | `domain/services/nlp_classifier_service.py` | ✅ Migrado |
| `app/services/importer.py` | `infrastructure/adapters/file_readers/` | ✅ Migrado |

### Adaptadores de Infraestructura Creados ✅

| Adaptador | Descripción |
|-----------|-------------|
| `FileReaderAdapter` | Lectura de CSV, RIS, BibTeX |
| `SqlAlchemyDocumentRepository` | Persistencia con SQLAlchemy |
| `SqlAlchemyPrismaLogRepository` | Logs PRISMA con SQLAlchemy |

### Casos de Uso Implementados ✅

| Caso de Uso | Archivo |
|-------------|---------|
| ImportDocumentsUseCase | `application/use_cases/import_documents.py` |
| AnalyzeCorpusUseCase | `application/use_cases/analyze_corpus.py` |
| ProcessPrismaUseCase | `application/use_cases/process_prisma.py` |

### Componentes Adicionales Completados ✅

| Componente | Descripción | Estado |
|------------|-------------|--------|
| `app/main.py` | Refactorizado a enrutador HTTP puro con DI | ✅ Completado |
| `dependency_injection.py` | Funciones helper `get_document_repository`, `get_prisma_log_repository`, `get_file_reader_adapter` | ✅ Completado |
| `analyze_corpus.py` | Corregido import faltante `List` | ✅ Corregido |
| `app/main_v2.py` | Eliminado (contenido superado por `main.py`) | ✅ Eliminado |

### Componentes de Fase 3 — 100% Completado ✅

| Componente | Cambio | Estado |
|------------|--------|--------|
| `visualizations/streamlit_app.py` | Corregidos campos `/import`: `duplicates_removed` → `duplicates_found`, `records_included` → `records_imported`. Versión actualizada a v3.0 | ✅ Completado |

---

## Fase 4: Validación ✅ COMPLETADA

| Tarea | Descripción | Estado |
|-------|-------------|--------|
| 4.1 | Pruebas de conectividad | ✅ 165/165 tests pasan en 1.07s |
| 4.2 | Validación de arquitectura | ✅ 6 bugs de producción corregidos |
| 4.3 | Tests unitarios del dominio | ✅ 149 tests — entidades, servicios, value objects, adaptadores |
| 4.4 | Tests de integración | ✅ 16 tests — flujo completo con SQLite en memoria |
| 4.5 | Documentación de operación | ✅ `docs/operacion.md` creado |

### Bugs corregidos durante Fase 4

| Archivo | Bug | Corrección |
|---------|-----|------------|
| `domain/value_objects/document_status.py` | `set` mutable como default en frozen dataclass — falla en Python 3.14 | Cambiado a `ClassVar[Set[str]]` |
| `domain/services/network_service.py` | Paréntesis de cierre extra en línea 91 — `SyntaxError` | Eliminado paréntesis sobrante |
| `infrastructure/adapters/__init__.py` | No exportaba `SqlAlchemyDocumentRepository` ni `SqlAlchemyPrismaLogRepository` | Agregados imports de persistencia |
| `infrastructure/__init__.py` | Importaba `Container` desde `config` en vez de `config.dependency_injection` — `ImportError` | Corregida ruta del import |
| `application/use_cases/import_documents.py` | `bulk_insert(df=df)` — argumento con nombre incorrecto | Cambiado a argumento posicional |
| `app/main.py` | Llamada a `get_logs_by_project()` inexistente en repositorio | Corregido a `find_by_project()` + serialización |

### Archivos de test creados

| Archivo | Cobertura |
|---------|-----------|
| `conftest.py` + `pytest.ini` | Configuración del entorno de tests |
| `tests/domain/value_objects/test_document_status.py` | `DocumentStatus`, `Status` enum (22 tests) |
| `tests/domain/services/test_normalizer.py` | `TextNormalizer` — texto, autores, keywords, dataframe (22 tests) |
| `tests/domain/services/test_deduplicator.py` | `DeduplicatorService` — DOI, título, fuzzy, auxiliares (8 tests) |
| `tests/domain/services/test_network.py` | `NetworkBuilder` — coautoría, keywords, co-papers, stats (18 tests) |
| `tests/infrastructure/adapters/test_file_reader.py` | `FileReaderAdapter` — CSV, BibTeX, RIS (16 tests) |

---

## Patrones Implementados

| Patrón | Ubicación | Propósito |
|--------|-----------|-----------|
| **Repository Pattern** | `domain/repositories/` + `infrastructure/adapters/persistence/` | Separar persistencia de lógica |
| **Dependency Injection** | `infrastructure/config/dependency_injection.py` | Inversión de control |
| **Result Pattern** | `shared/kernel/result.py` | Manejo explícito de errores |
| **DTO Pattern** | `application/dto/` | Transferencia de datos entre capas |
| **Adapter Pattern** | `infrastructure/adapters/` | Adaptar servicios externos |

---

## Reglas de Arquitectura

1. ✅ **El dominio NO importa nada de infrastructure**
2. ✅ **Las interfaces definen QUÉ hace, no CÓMO**
3. ✅ **Inversión de control**: implementaciones dependen del dominio
4. ✅ **Entidades puras** sin dependencias de frameworks
5. ✅ **Servicios de dominio** encapsulan lógica de negocio

---

---

## Fase 5: Mejoras Analíticas ✅ EN CURSO

### Iteración 5.1 — Mapa Bibliométrico de Palabras Clave ✅ Completado (2026-04-06)

Mejora del servicio de dominio `NetworkBuilder.create_keyword_network` y del frontend de keywords para producir un mapa bibliométrico al estilo VOSviewer.

#### Cambios en dominio (`domain/services/network_service.py`)

| Cambio | Descripción |
|--------|-------------|
| Fuerza de asociación en aristas | `association_strength = c_ij / (w_i × w_j)` — normaliza co-ocurrencias por frecuencia individual |
| Detección de comunidades | `greedy_modularity_communities(G, weight='weight')` → atributo `cluster` en cada nodo |

#### Cambios en frontend

| Archivo | Cambio |
|---------|--------|
| `components/network.py` | Nueva función `render_bibliometric_keyword_map`: nodos por cluster (color), tamaño por frecuencia, aristas por fuerza de asociación |
| `views/keywords.py` | Reescrito: usa `render_bibliometric_keyword_map`, slider de etiquetas visibles, tabla por cluster, panel de interpretación |

---

---

## Fase 6: Correcciones Metodológicas Urgentes ✅ COMPLETADA (2026-04-06)

> Errores que afectan la credibilidad del análisis ante revisores con conocimiento bibliométrico.
> **Prioridad máxima — atacar antes de cualquier feature nueva.**

### 6.1 — Corregir `citation_rate` y completar métricas de impacto citacional ✅

**Problema.** `calculate_citation_impact` calcula `citation_rate = (avg_citations / n_docs) * 100`, que no tiene interpretación bibliométrica definida.

**Corrección.** Eliminar `citation_rate` y añadir:

| Métrica | Fórmula | Justificación |
|---------|---------|---------------|
| `median_citations` | mediana de citas | La distribución de citas es asimétrica (ley de Price); la mediana es más representativa que la media |
| `i10_index` | documentos con ≥ 10 citas | Estándar de Google Scholar, complementario al h-index |
| `uncited_documents` | count(citas == 0) | Indicador de calidad — porcentaje de literatura no absorbida por la comunidad |
| `uncited_percentage` | uncited / total × 100 | Ídem, en porcentaje |

**Archivos:**
- `src/domain/services/bibliometric_service.py` — función `calculate_citation_impact`
- `visualizations/views/dashboard.py` — tab "Impacto Citacional", función `_render_kpis`

---

### 6.2 — Añadir nota aclaratoria sobre el h-index ✅

**Problema.** El h-index mostrado es el del corpus cargado, no el h-index global del área ni de los autores. Sin esta aclaración, un investigador puede malinterpretarlo.

**Corrección.** Añadir texto explicativo en la UI junto a cada métrica h-index:
- Dashboard KPI: `"h-index del corpus analizado (≠ h-index global)"`
- Tab Autores: tooltip o caption aclaratorio

**Archivos:**
- `visualizations/views/dashboard.py`
- `visualizations/views/authors.py`

---

### 6.3 — Renombrar "Co-Papéis" o implementar Bibliographic Coupling real ✅ (Opción A aplicada)

**Problema.** El tab "Co-Papéis" conecta documentos que comparten autores (co-autoría a nivel documento), no documentos que comparten referencias bibliográficas. Bibliographic Coupling (Kessler 1963) son cosas distintas.

**Opción A — Renombrar (1h, prioritaria):**
- Renombrar tab a "Documentos por Autoría Compartida"
- Actualizar descripción en la UI

**Opción B — Implementar Bibliographic Coupling real (6h, posterior):**
- Requiere campo `references` (lista de DOIs o títulos normalizados) en el corpus
- Nuevo método `create_bibliographic_coupling_network` en `network_service.py`
- Peso de arista: `|refs_A ∩ refs_B| / sqrt(|refs_A| × |refs_B|)` (similitud coseno normalizada)
- Requiere mejoras en los parsers CSV/RIS para extraer referencias

**Decisión inmediata:** Aplicar Opción A. Planificar Opción B en Fase 9.

**Archivos (Opción A):**
- `visualizations/views/dashboard.py` — renombrar tab
- `visualizations/views/copapers.py` — actualizar título y descripción
- `README.md` + planes de trabajo

---

### 6.4 — Corregir bloqueo de deduplicación fuzzy ✅

**Problema.** El bloqueo por `title[:6]` ignora artículos iniciales ("A...", "The...", "An...", "El...", "Los..."). Dos documentos duplicados cuyos títulos empiezan con artículos distintos nunca se compararán.

**Corrección.** Extraer la primera palabra significativa del título (excluyendo stopwords) para calcular el bloque:

```python
_STOP_BLOCK = {'a', 'an', 'the', 'of', 'in', 'on', 'for', 'and', 'or',
               'to', 'with', 'el', 'la', 'los', 'las', 'un', 'una', 'de'}

def _block_key(title: str) -> str:
    tokens = title.lower().split()
    significant = [t for t in tokens if t not in _STOP_BLOCK and len(t) > 2]
    return significant[0][:6] if significant else title[:6]
```

**Archivo:**
- `src/domain/services/deduplicator_service.py`

---

## Fase 7: Alto Impacto — Indicadores Bibliométricos Ausentes ✅ COMPLETADA (2026-04-06)

> Indicadores estándar que los investigadores esperan encontrar en una herramienta bibliométrica seria.
> Atacar en orden después de completar Fase 6.

### 7.1 — Índice de Colaboración y distribución de autoría ✅

**Indicadores a implementar:**

| Indicador | Fórmula | Descripción |
|-----------|---------|-------------|
| Collaboration Index (CI) | Σ autores / n_documentos | Promedio de autores por documento |
| Single-author % | docs con 1 autor / total × 100 | Investigación individual vs colectiva |
| Multi-author % | docs con > 1 autor / total × 100 | Ídem |

**Archivos:**
- `src/domain/services/bibliometric_service.py` — nuevo método `calculate_collaboration_index`
- `visualizations/views/dashboard.py` — añadir métricas en tab "Autores & Revistas"
- `app/main.py` — incluir en respuesta de `/analysis`

---

### 7.2 — Bradford's Law (núcleo de revistas) ✅

**Fundamento.** La ley de Bradford (1934) identifica el núcleo reducido de revistas que concentra la mayor parte de la producción científica. Es análisis estándar en revisiones bibliométricas.

**Implementación:**

```python
@staticmethod
def calculate_bradford_zones(documents: pd.DataFrame) -> dict:
    """
    Divide las revistas en 3 zonas Bradford con producción equivalente.
    Zona 1 (núcleo): pocas revistas, 1/3 de los documentos.
    Zona 2: más revistas, otro 1/3.
    Zona 3: cola larga, el último 1/3.
    Retorna: zonas con listas de revistas, Bradford multiplier.
    """
```

**Visualización:** gráfico log-linear (revistas acumuladas vs producción acumulada) con las 3 zonas coloreadas.

**Archivos:**
- `src/domain/services/bibliometric_service.py`
- `app/main.py` — nuevo endpoint `GET /analysis/bradford`
- `visualizations/views/dashboard.py` — nuevo tab o sub-sección en "Autores & Revistas"

---

### 7.3 — Lotka's Law (productividad de autores) ✅

**Fundamento.** La ley de Lotka (1926) establece que el número de autores que publican n artículos es proporcional a 1/n². Valida si el corpus sigue el patrón esperado.

**Implementación:**

```python
@staticmethod
def calculate_lotka_distribution(documents: pd.DataFrame) -> dict:
    """
    Calcula distribución observada de productividad de autores.
    Compara con la predicción de Lotka: f(n) = C / n^a  (típicamente a≈2).
    Retorna: distribución observada, coeficiente ajustado, bondad de ajuste.
    """
```

**Visualización:** gráfico log-log con distribución observada vs predicha.

**Archivos:**
- `src/domain/services/bibliometric_service.py`
- `app/main.py` — incluir en respuesta de `/analysis/authors`
- `visualizations/views/authors.py` — nueva sección

---

### 7.4 — Price Index (obsolescencia de la literatura) ⏳

**Fundamento.** El Price Index mide el porcentaje de referencias con menos de 5 años de antigüedad respecto al año de publicación del artículo. Indica si el área cita literatura reciente (campo activo) o clásica (campo maduro).

**Nota:** Requiere el campo `references` con año de publicación, o puede estimarse con el campo `year` del propio documento comparado con la distribución temporal del corpus.

**Archivos:**
- `src/domain/services/bibliometric_service.py` — nuevo método `calculate_price_index`
- `app/main.py` — incluir en `/analysis`
- `visualizations/views/dashboard.py` — añadir en tab "Impacto Citacional"

---

### 7.5 — Análisis por Países ✅

**Indicadores:**
- Producción por país (documentos con al menos un autor afiliado)
- Índice de Colaboración Internacional: % artículos con autores de > 1 país
- Red de colaboración entre países (co-autoría internacional)
- Evolución temporal de los top-5 países

**Origen del dato.** El CSV de Scopus exporta `Affiliations` con formato `"Institution, City, Country"`. El parser CSV debe extraer el país del último segmento.

**Visualización:** `px.choropleth` de Plotly + red de colaboración entre países.

**Archivos:**
- `src/infrastructure/adapters/file_readers/__init__.py` — extraer campo `country` en el parser CSV
- `src/domain/services/bibliometric_service.py` — nuevo método `calculate_country_distribution`
- `app/main.py` — nuevo endpoint `GET /analysis/countries`
- `visualizations/views/dashboard.py` — nuevo tab "Mapa Mundial"

---

### 7.6 — Exportación de Resultados ✅

**Prioridad alta.** Sin exportación, la aplicación es un visor pero no una herramienta de trabajo para investigadores que necesitan incluir datos en sus papers.

**Formatos a exportar:**

| Exportación | Formato | Uso |
|-------------|---------|-----|
| Lista de artículos incluidos | CSV/Excel | Tabla PRISMA final para el paper |
| Métricas por autor | CSV/Excel | Tabla de autores más productivos |
| Red de coautoría | GraphML | Importar a Gephi o VOSviewer |
| Nodos y aristas de keywords | CSV (dos archivos) | Importar a VOSviewer |
| Resumen PRISMA | CSV | Diagrama de flujo con conteos |

**Archivos:**
- `app/main.py` — nuevos endpoints `GET /export/documents`, `GET /export/authors`, `GET /export/network-graphml`, `GET /export/keywords-nodes`, `GET /export/keywords-edges`, `GET /export/prisma-summary`
- `visualizations/views/dashboard.py` + otros views — botones `st.download_button`

---

### 7.7 — Integración SJR para Cuartiles Q1/Q2/Q3/Q4 ✅

**Fundamento.** El archivo SJR es descargable gratuitamente desde SCImago cada año. Permite cruzar las revistas del corpus con su cuartil por categoría temática.

**Implementación:**
- Descargar y parsear el CSV anual de SCImago (`scimagojr YYYY.csv`)
- Nuevo servicio en infrastructure: `SJRLookupService`
- Cruzar revistas del corpus en `bibliometric_service.py`
- Mostrar distribución Q1/Q2/Q3/Q4 en el dashboard

**Archivos:**
- `src/infrastructure/adapters/sjr_reader.py` — nuevo adaptador
- `src/domain/services/bibliometric_service.py` — método `calculate_journal_quartiles`
- `app/main.py` — endpoint `GET /analysis/journals`
- `visualizations/views/dashboard.py` — gráfico de distribución por cuartiles

---

## Fase 8: Mejoras NLP y Red de Keywords ✅ COMPLETADA

### 8.1 — K óptimo automático y LDA como alternativa ✅

**Problema.** El usuario no sabe cuántos clusters pedir. K-Means en espacio TF-IDF de alta dimensión no garantiza clusters interpretables.

**Mejoras:**
1. Añadir método `find_optimal_clusters` con silhouette score (muestra gráfico del codo)
2. Implementar LDA (`sklearn.decomposition.LatentDirichletAllocation`) como alternativa — genera distribuciones probabilísticas de temas, más interpretable
3. Añadir stopwords en español (corpus de SciELO/Redalyc es bilingüe)

**Archivos:**
- `src/domain/services/nlp_classifier_service.py`
- `app/main.py` — añadir parámetro `method: str = "kmeans"` en `/nlp/clusters`
- `visualizations/views/nlp.py` — selector de método + gráfico de silhouette

---

### 8.2 — Separar Author Keywords vs Index Keywords ✅

**Problema.** Scopus exporta `Author Keywords` e `Index Keywords` en columnas separadas. WoS exporta `Author Keywords` y `Keywords Plus`. Mezclarlas contamina el mapa.

**Mejoras:**
1. Parser CSV: extraer ambas columnas por separado
2. Parser RIS: separar tags `KW` (author) de `DE` o equivalentes
3. `create_keyword_network` acepta parámetro `keyword_type: Literal["author", "index", "all"] = "all"`
4. UI: selector en la vista de keywords

**Archivos:**
- `src/infrastructure/adapters/file_readers/__init__.py`
- `src/domain/services/network_service.py`
- `app/main.py` — añadir parámetro `keyword_type` en `/network/keywords`
- `visualizations/views/keywords.py` — selector

---

## Fase 9: Análisis Avanzados ⏳ PENDIENTE (largo plazo)

### 9.1 — Bibliographic Coupling Real ⏳

Requiere campo `references` (lista de DOIs o títulos de referencias bibliográficas).

- Nuevo método `create_bibliographic_coupling_network` en `network_service.py`
- Peso: `|refs_A ∩ refs_B| / sqrt(|refs_A| × |refs_B|)` (similitud coseno normalizada)
- Mejoras en parsers para extraer `cited_references` de CSV Scopus y RIS WoS

---

### 9.2 — Análisis de Co-Citación ⏳

Co-citación (Small 1973): conecta documentos que son citados juntos frecuentemente por otros artículos. Contraparte intelectual del bibliographic coupling.

- Nuevo método `create_cocitation_network` en `network_service.py`
- Requiere el mismo campo `references` que 9.1

---

### 9.3 — Mapa Temático (Centralidad vs Densidad) ⏳

El mapa temático de Cobo et al. (2011), base de Bibliometrix, clasifica clusters de keywords en 4 cuadrantes por centralidad (grado externo) y densidad (grado interno):

| Cuadrante | Centralidad | Densidad | Interpretación |
|-----------|-------------|---------|----------------|
| Motor themes | Alta | Alta | Temas maduros y centrales del área |
| Niche themes | Baja | Alta | Temas especializados o periféricos |
| Emerging themes | Alta | Baja | Temas en consolidación o en declive |
| Basic themes | Baja | Baja | Temas marginales o transversales |

Requiere la red de keywords ya calculada. Nuevo método en `bibliometric_service.py` + nuevo tab o panel en `keywords.py`.

---

## Tabla Maestra de Prioridades

| Fase | Ítem | Esfuerzo | Dependencias | Estado |
|------|------|----------|--------------|--------|
| 6.1 | Corregir `citation_rate` + i10, median, uncited | 2h | — | ✅ |
| 6.2 | Nota aclaratoria h-index | 30min | — | ✅ |
| 6.3 | Renombrar co-papéis (Opción A) | 1h | — | ✅ |
| 6.4 | Corregir bloqueo fuzzy | 1h | — | ✅ |
| 7.1 | Índice de colaboración | 2h | — | ✅ |
| 7.2 | Bradford's Law | 3h | — | ✅ |
| 7.3 | Lotka's Law | 2h | — | ✅ |
| 7.4 | Price Index | 2h | campo references | ⏳ |
| 7.5 | Análisis por países | 4h | — | ✅ |
| 7.6 | Exportación CSV | 4h | — | ✅ |
| 7.7 | Cuartiles SJR/SCImago | 4h | archivo SCImago | ✅ |
| 8.1 | LDA + silhouette k óptimo | 3h | — | ✅ |
| 8.2 | Author Keywords vs Index Keywords | 3h | parsers | ✅ |
| 9.1 | Bibliographic Coupling real | 6h | campo references | ⏳ |
| 9.2 | Co-citación | 5h | campo references | ⏳ |
| 9.3 | Mapa temático centralidad/densidad | 5h | red keywords | ⏳ |

---

## Próximos Pasos inmediatos

> Estado al 2026-04-14: Fases 1–8 completadas. Pendiente: Fase 7.4 (requiere campo `references`), Fase 9 (análisis avanzados, largo plazo), e iteraciones frontend I, J, G.

1. **Iteraciones I + J (frontend)** — conectar correcciones metodológicas (Fase 6) y nuevos indicadores (Fase 7) a la UI: `median_citations`, `i10_index`, mapa mundial, Bradford, Lotka, cuartiles SJR
2. **G.2 — Exportación desde UI** — botones `st.download_button` en todas las vistas (CSV, GraphML, Excel)
3. **G.5 — Tests E2E** — integración frontend ↔ backend para flujo completo PRISMA
4. **Fase 9** — Bibliographic Coupling real, co-citación, mapa temático (largo plazo, requieren campo `references`)

---
© 2026 BiblioAnalyzer Team