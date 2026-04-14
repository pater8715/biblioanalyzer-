# BiblioAnalyzer (v3.2.0)

Plataforma integral de análisis bibliométrico para investigadores y académicos. Gestiona múltiples investigaciones mediante un sistema de **Proyectos**, importa literatura científica desde diversas fuentes (Scopus, WoS, SciELO, Redalyc, BibTeX) y automatiza el flujo de trabajo de la **Metodología PRISMA** con rigor científico.

La plataforma limpia, deduplica y analiza los registros mediante técnicas avanzadas de bibliometría, teoría de grafos y Procesamiento de Lenguaje Natural (NLP).

---

## Características Principales

1. **Gestión por Proyectos**: Persistencia y aislamiento de datos por investigación.
2. **Importación Multi-Formato**: CSV (Scopus), RIS (WoS), BibTeX — con detección automática de plataforma y trazabilidad por fuente.
3. **Metodología PRISMA Completa**:
   - Gestión de bases de datos importadas: activar/desactivar fuentes antes del cribado, eliminar permanentemente.
   - **Panel de palabras clave de cribado**: define términos de inclusión (resaltado verde) y exclusión (resaltado rojo) globales.
   - Filtro por rango de años (mínimo y máximo).
   - Deduplicación automática (fuzzy matching con bloqueo por palabra significativa — robusto ante artículos iniciales).
   - Filtro por palabras clave negativas (exclusión masiva automática).
   - **Cribado manual con resaltado inteligente**: keywords y abstract resaltados según listas configuradas.
   - **Traducción automática del abstract al español** (Google Translate vía `deep-translator`).
   - Diagrama de flujo PRISMA con conteos actualizados en tiempo real.
4. **Reutilización de Bases entre Proyectos**: importa una base desde otro proyecto como copia independiente.
5. **Dashboard Analítico Unificado** — 9 tabs en un solo panel:

   | Tab | Contenido |
   |-----|-----------|
   | Producción Temporal | Evolución anual, año más productivo, promedio anual |
   | Autores & Revistas | Rankings, Índice de Colaboración, Ley de Bradford, exportación CSV |
   | Impacto Citacional | H-Index, G-Index, i10-Index, mediana de citas, documentos sin citar |
   | Red de Coautoría | Indicadores de red (nodos, aristas, densidad, componentes) |
   | Métricas por Autor | H-Index, G-Index, i10-Index individual — acotados al corpus |
   | Redes de Colaboración | Grafo interactivo de coautoría con Jaccard y fuerza de asociación |
   | Red de Palabras Clave | Mapa bibliométrico VOSviewer-style: clusters temáticos, fuerza de asociación normalizada |
   | Autoría Compartida | Documentos vinculados por autores en común |
   | NLP & Clustering | Clustering temático K-Means + LDA, selección automática de k por silhouette score |

   Selector de corpus: analizar solo incluidos, todo el corpus, o solo sin cribar.

6. **Indicadores Bibliométricos Avanzados**:
   - **Índice de Colaboración (IC)**: promedio de autores por documento, % autor único vs multi-autor.
   - **Ley de Bradford**: núcleo de revistas por zonas con Bradford multiplier.
   - **Ley de Lotka**: distribución observada vs predicha de productividad de autores.
   - **Distribución por países**: producción científica por país desde campo `country` o afiliación.
   - **i10-Index**: documentos con ≥10 citas, por corpus y por autor.
   - **Mediana de citas**: complementa la media ante distribuciones asimétricas (ley de Price).
   - **Documentos sin citar**: indicador de absorción del corpus por la comunidad científica.
   - **Cuartiles SJR (Q1/Q2/Q3/Q4)**: cruce automático con SCImago Journal Rank 2024 — 31 000+ revistas indexadas.

7. **Exportación de Resultados**:
   - Lista de documentos incluidos (CSV)
   - Métricas por autor — H-Index, G-Index, i10, citas (CSV)
   - Resumen del flujo PRISMA (CSV)

---

## Arquitectura

### Backend — Hexagonal (Clean Architecture)

```
biblioanalyzer/
├── app/
│   └── main.py                     # Enrutador FastAPI puro (sin lógica de negocio)
│
└── src/
    ├── domain/                     # NÚCLEO — sin dependencias externas
    │   ├── entities/
    │   │   ├── document.py         # Entidad Document
    │   │   ├── author.py           # Entidad Author
    │   │   └── prisma_log.py       # Entidad PrismaLog
    │   ├── value_objects/
    │   │   ├── doi.py              # Value Object DOI
    │   │   └── document_status.py  # Estados PRISMA (raw, included, excluded_*)
    │   ├── repositories/           # Interfaces (puertos)
    │   │   ├── document_repository.py
    │   │   ├── author_repository.py
    │   │   └── prisma_log_repository.py
    │   └── services/               # Servicios de dominio
    │       ├── bibliometric_service.py   # Indicadores bibliométricos (H, G, i10, Bradford, Lotka, CI, países)
    │       ├── network_service.py        # Grafos con fuerza de asociación y clusters temáticos
    │       ├── normalizer_service.py     # Normalización de texto
    │       ├── deduplicator_service.py   # Deduplicación fuzzy con bloqueo por palabra significativa
    │       └── nlp_classifier_service.py # Clustering temático K-Means + TF-IDF
    │
    ├── application/                # CASOS DE USO
    │   ├── use_cases/
    │   │   ├── import_documents.py # Importación + normalización + tracking por fuente
    │   │   ├── analyze_corpus.py   # Análisis bibliométrico
    │   │   └── process_prisma.py   # Flujo PRISMA completo
    │   └── dto/
    │
    ├── infrastructure/             # ADAPTADORES
    │   ├── adapters/
    │   │   ├── persistence/
    │   │   │   ├── models/
    │   │   │   │   ├── document_db.py
    │   │   │   │   └── prisma_log_db.py
    │   │   │   ├── sqlalchemy_document_repository.py
    │   │   │   └── sqlalchemy_prisma_log_repository.py
    │   │   └── file_readers/       # Lectores CSV, RIS, BibTeX
    │   └── config/
    │       ├── config.py           # Constantes y configuración global
    │       ├── database.py         # SQLite / SQLAlchemy
    │       └── dependency_injection.py
    │
    └── shared/kernel/
        ├── result.py               # Tipo Result<T, E>
        └── errors.py               # Excepciones de dominio
```

### Frontend — Streamlit Modular

```
visualizations/
├── streamlit_app.py               # Router: pantalla bienvenida + sidebar
├── api_client.py                  # Cliente HTTP centralizado (GET, POST, DELETE)
├── components/
│   ├── styles.py                  # CSS global — tema claro, indigo #4f46e5
│   ├── charts.py                  # Gráficos Plotly reutilizables
│   └── network.py                 # render_network_plotly + render_bibliometric_keyword_map
└── views/
    ├── importer.py                # Subir archivo + reutilizar base de otro proyecto
    ├── prisma.py                  # Flujo PRISMA completo + gestor de fuentes + cribado
    ├── dashboard.py               # 9 tabs analíticos + exportación
    ├── authors.py                 # H-Index, G-Index, i10, Ley de Lotka
    ├── networks.py                # Red de coautoría interactiva
    ├── keywords.py                # Mapa bibliométrico VOSviewer-style
    ├── copapers.py                # Documentos por autoría compartida
    └── nlp.py                     # Clustering temático K-Means
```

---

## Endpoints API

### Health & Proyectos

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/projects` | Lista de proyectos existentes |

### Importación

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/import` | Importa un archivo (CSV/RIS/BibTeX) |
| GET | `/import/sources` | Fuentes importadas por proyecto |
| GET | `/import/all-sources` | Fuentes de todos los proyectos |
| POST | `/import/copy-source` | Copia base entre proyectos |
| DELETE | `/import/source` | Elimina todos los docs de una fuente |

### PRISMA

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/prisma/select-sources` | Activa/desactiva fuentes para el cribado |
| POST | `/prisma/process` | Deduplicación sobre documentos `raw` |
| POST | `/prisma/filter/year` | Excluye por rango de años |
| POST | `/prisma/filter/keywords` | Excluye por palabras clave negativas |
| POST | `/prisma/filter/manual` | Actualiza estado de un documento |
| GET | `/prisma/documents` | Lista docs por estado |
| GET | `/prisma` | Resumen PRISMA + logs |

### Análisis

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/analysis` | Análisis completo: producción, impacto, colaboración, Bradford — `status`: `included`/`raw`/`all` |
| GET | `/analysis/authors` | H-Index, G-Index, i10, Ley de Lotka por autor |
| GET | `/analysis/journals` | Distribución Q1/Q2/Q3/Q4 por cuartil SJR |
| GET | `/analysis/countries` | Producción científica por país |

### Redes

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/network` | Red de coautoría |
| GET | `/network/keywords` | Mapa de co-ocurrencia de keywords — parámetro `keyword_type`: all / author / index |
| GET | `/network/copapers` | Red de documentos por autoría compartida |

### NLP

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/nlp/clusters` | Clustering temático — parámetro `method`: kmeans / lda |
| GET | `/nlp/optimal-k` | Silhouette score para k=2..N, sugiere k óptimo |

### Exportación

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/export/documents` | Lista de documentos del corpus (CSV) |
| GET | `/export/authors` | Métricas por autor: H, G, i10, citas (CSV) |
| GET | `/export/prisma-summary` | Resumen del flujo PRISMA (CSV) |

Documentación interactiva disponible en `http://127.0.0.1:8001/docs`.

---

## Indicadores Bibliométricos Implementados

| Indicador | Descripción | Referencia |
|-----------|-------------|------------|
| H-Index | Mayor h tal que h papers tienen ≥ h citas | Hirsch (2005) |
| G-Index | Mayor g tal que los top-g papers acumulan ≥ g² citas | Egghe (2006) |
| i10-Index | Documentos con ≥ 10 citas | Google Scholar |
| Mediana de citas | Valor central de la distribución citacional | — |
| % documentos sin citar | Fracción del corpus no absorbida por la comunidad | — |
| Índice de Colaboración (IC) | Promedio de autores por documento | Price & Beaver (1966) |
| Bradford's Law | Núcleo de revistas con mayor concentración de producción | Bradford (1934) |
| Lotka's Law | Distribución de productividad de autores f(n) ≈ A₁/n² | Lotka (1926) |
| Fuerza de Asociación | s(i,j) = c_ij / (w_i × w_j) — normaliza co-ocurrencias | Van Eck & Waltman (2007) |
| Jaccard (coautoría) | Similitud entre pares de autores | — |

> **Nota sobre el H-Index:** Los índices calculados están acotados al corpus analizado, no representan el H-Index global del autor ni del área. Un autor con H-Index 3 en el corpus puede tener un H-Index global mayor.

---

## Flujo de Trabajo

```
1. IMPORTAR
   └── Sube CSV (Scopus) / RIS (WoS) / BibTeX
       → Documentos en estado "raw", trazados por fuente/plataforma

2. PRISMA — Cribado
   ├── Gestión de fuentes: activar/desactivar bases de datos importadas
   ├── Filtro de año: excluir fuera del rango temporal
   ├── Deduplicación automática: elimina duplicados por título/DOI
   ├── Filtro por palabras clave: exclusión masiva por términos negativos
   ├── Cribado manual: revisión uno a uno con resaltado inteligente
   └── Diagrama PRISMA: flujograma con conteos en tiempo real

3. ANÁLISIS — Corpus "included" (o todo el corpus según selector)
   ├── Dashboard: producción, autores, impacto, colaboración, Bradford
   ├── Autores: H-Index, G-Index, i10, Ley de Lotka
   ├── Redes: coautoría / mapa bibliométrico keywords / autoría compartida
   ├── NLP: clustering K-Means / LDA, selección automática de k, distribución probabilística LDA
   └── Exportar: documentos CSV, autores CSV, resumen PRISMA CSV
```

---

## Estados de Documentos (PRISMA)

| Estado | Descripción |
|--------|-------------|
| `raw` | Recién importado, pendiente de cribado |
| `included` | Aprobado — forma parte del corpus de análisis |
| `excluded_duplicate` | Excluido por deduplicación |
| `excluded_year` | Excluido por rango de años |
| `excluded_keyword` | Excluido por palabras clave negativas |
| `excluded_manual` | Excluido en cribado manual |
| `excluded_source` | Fuente desactivada temporalmente |

---

## Instalación y Ejecución

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Iniciar el backend (puerto 8001)
uvicorn app.main:app --port 8001 --reload

# 3. Iniciar el frontend (en otra terminal)
streamlit run visualizations/streamlit_app.py
```

**Inicio rápido en Windows** — ejecuta `start.bat` para levantar ambos servicios en ventanas separadas.

> El frontend se conecta automáticamente a `http://127.0.0.1:8001`.

---

## Tecnologías

| Capa | Tecnología |
|------|-----------|
| Backend API | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Persistencia | SQLite + SQLAlchemy |
| Análisis | Pandas, NumPy, Scikit-Learn |
| Grafos | NetworkX, PyVis |
| Visualización | Plotly |
| NLP | Scikit-Learn (K-Means, LDA, TF-IDF, silhouette score) |
| Deduplicación | TheFuzz + python-Levenshtein |
| Traducción | deep-translator (Google Translate) |
| Lectura de archivos | rispy (RIS), bibtexparser (BibTeX) |

---

## Estado del Proyecto

| Componente | Estado |
|-----------|--------|
| Arquitectura hexagonal backend | ✅ Completo |
| Importación multi-formato (CSV, RIS, BibTeX) | ✅ Completo |
| Trazabilidad por fuente/plataforma | ✅ Completo |
| Flujo PRISMA completo (5 etapas) | ✅ Completo |
| Gestión de fuentes importadas | ✅ Completo |
| Reutilización de bases entre proyectos | ✅ Completo |
| Dashboard analítico con 9 tabs | ✅ Completo |
| Indicadores avanzados (Bradford, Lotka, IC, i10, países) | ✅ Completo |
| Mapa bibliométrico de keywords (VOSviewer-style) | ✅ Completo |
| Redes computacionales | ✅ Completo |
| Clustering temático K-Means + LDA con silhouette score | ✅ Completo |
| Separación Author Keywords / Index Keywords | ✅ Completo |
| Exportación CSV (documentos, autores, PRISMA) | ✅ Completo |
| Correcciones metodológicas (h-index, deduplicación, nomenclatura) | ✅ Completo |
| Tests unitarios e integración | ⏳ Pendiente |
| Cuartiles SJR/Q1-Q4 (SCImago 2024, 31 000+ revistas) | ✅ Completo |
| Bibliographic Coupling real (por referencias) | ⏳ Pendiente |
| Análisis de co-citación | ⏳ Pendiente |
| Mapa temático (centralidad vs densidad) | ⏳ Pendiente |

---

© 2026 BiblioAnalyzer Platform
