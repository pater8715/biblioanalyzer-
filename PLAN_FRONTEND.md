# Plan de Refactorización — Frontend BiblioAnalyzer

## Estado actual
- Archivo monolítico: `visualizations/streamlit_app.py` (~780 líneas)
- 14 llamadas `requests.get/post` dispersas sin centralizar
- Patrón `if res.status_code == 200` repetido en cada sección
- `template="plotly_dark"` + `plot_bgcolor='rgba(0,0,0,0)'` repetido 8 veces
- CSS de 60 líneas embebido en la lógica
- Sin separación de responsabilidades

---

## Estructura objetivo

```
visualizations/
├── streamlit_app.py          # Enrutador puro (~40 líneas)
├── api_client.py             # Cliente HTTP centralizado
├── components/
│   ├── __init__.py
│   ├── charts.py             # Fábrica de figuras Plotly (dark theme)
│   ├── network.py            # Renderizado de grafos
│   └── styles.py             # CSS como constante
└── pages/
    ├── __init__.py
    ├── importer.py
    ├── dashboard.py
    ├── prisma.py
    ├── authors.py
    ├── networks.py
    ├── keywords.py
    ├── copapers.py
    └── nlp.py
```

---

## Fase 0 — Scaffolding

| # | Tarea | Estado |
|---|-------|--------|
| 0.1 | Crear directorios `components/` y `pages/` con `__init__.py` vacíos | ✅ Completado |

**Validación:** `python -c "from components import styles; from pages import importer"` sin ImportError.

---

## Fase 1 — Módulos de soporte (paralelos entre sí)

| # | Tarea | Archivo | Estado |
|---|-------|---------|--------|
| 1.1 | Extraer CSS como constante | `components/styles.py` | ✅ Completado |
| 1.2 | Crear cliente HTTP centralizado | `api_client.py` | ✅ Completado |
| 1.3 | Extraer renderizador de grafos | `components/network.py` | ✅ Completado |
| 1.4 | Crear fábrica de gráficos Plotly | `components/charts.py` | ✅ Completado |
| 1.5 | Actualizar `components/__init__.py` | `components/__init__.py` | ✅ Completado |

### Detalle de interfaces

**1.1 — `components/styles.py`**
```python
PREMIUM_CSS: str  # Bloque <style>...</style> completo (líneas 16-76 del monolito)
```
No importa Streamlit. Solo la constante.

**1.2 — `api_client.py`**
```python
API_URL: str = "http://127.0.0.1:8001"

class APIError(Exception):
    status_code: int
    detail: str

def get(endpoint: str, params: dict = None) -> dict: ...
def post_form(endpoint: str, data: dict = None, files: dict = None) -> dict: ...
```
- `timeout=30` en todas las llamadas
- `status >= 400` → lanza `APIError(status_code, response.text)`
- `ConnectionError/Timeout` → lanza `APIError(status_code=0, detail="Servidor no disponible")`
- No importa Streamlit

**1.3 — `components/network.py`**
```python
def render_network_plotly(
    graph_data: dict,
    title: str = "Red",
    node_color: str = "#818cf8",
    edge_color: str = "rgba(148,163,184,0.3)"
) -> None: ...
```
Extrae líneas 83–143 del monolito sin cambios de lógica.
Imports: `streamlit`, `plotly.graph_objects`, `networkx`, `math`

**1.4 — `components/charts.py`**
```python
PLOTLY_LAYOUT_BASE: dict = {
    "template": "plotly_dark",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "paper_bgcolor": "rgba(0,0,0,0)"
}

def area_chart(df, x: str, y: str, color: str = "#38bdf8", **kwargs) -> Figure: ...
def bar_chart_h(df, x: str, y: str, color: str = "#a855f7", sort_asc: bool = True, **kwargs) -> Figure: ...
def bar_chart_v(df, x: str, y: str, color: str = "#f472b6", **kwargs) -> Figure: ...
def bar_chart_color_scale(df, x: str, y: str, color_col: str, scale: str = "Viridis", **kwargs) -> Figure: ...
def pie_chart(df, names: str, values: str, color_seq=None, **kwargs) -> Figure: ...
```
Cada función aplica `PLOTLY_LAYOUT_BASE` via `fig.update_layout(...)` antes de retornar.
NO llama `st.plotly_chart()` — solo construye y retorna figuras.

**1.5 — `components/__init__.py`**
```python
from .styles import PREMIUM_CSS
from .charts import area_chart, bar_chart_h, bar_chart_v, bar_chart_color_scale, pie_chart
from .network import render_network_plotly
```

---

## Fase 2 — Páginas (orden de complejidad creciente)

**Contrato uniforme:** todas exponen `render(project_id: str) -> None`

**Reglas obligatorias:**
- ❌ Nunca `requests.get/post` directo → ✅ usar `api_client.get/post_form`
- ❌ Nunca CSS inline → ✅ importar `PREMIUM_CSS`
- ❌ Nunca figuras Plotly inline si `charts.py` las cubre → ✅ usar fábrica

| # | Tarea | Archivo | Endpoints | Líneas origen | Estado |
|---|-------|---------|-----------|---------------|--------|
| 2.1 | Página importador | `pages/importer.py` | `POST /import` | 203–234 | ✅ Completado |
| 2.2 | Página dashboard | `pages/dashboard.py` | `GET /analysis` | 240–356 | ✅ Completado |
| 2.3 | Página autores | `pages/authors.py` | `GET /analysis/authors` | 570–626 | ✅ Completado |
| 2.4 | Página redes coautoría | `pages/networks.py` | `GET /network` | 632–669 | ✅ Completado |
| 2.5 | Página red keywords | `pages/keywords.py` | `GET /network/keywords` | 675–708 | ✅ Completado |
| 2.6 | Página co-papéis | `pages/copapers.py` | `GET /network/copapers` | 714–736 | ✅ Completado |
| 2.7 | Página NLP | `pages/nlp.py` | `GET /nlp/clusters` | 742–777 | ✅ Completado |
| 2.8 | Página PRISMA (más compleja) | `pages/prisma.py` | 6 endpoints | 360–565 | ✅ Completado |
| 2.9 | Actualizar `pages/__init__.py` | `pages/__init__.py` | — | — | ✅ Completado |

### Detalle páginas especiales

**2.8 — `pages/prisma.py`** (dividida en subfunciones privadas)
```python
def render(project_id: str) -> None:
    # Orquesta las 3 subfunciones
    ...

def _render_wizard(project_id: str, summary: dict) -> None:
    # 5 expanders con los filtros (año, duplicados, keywords, manual)
    ...

def _render_prisma_diagram(summary: dict) -> None:
    # Diagrama HTML con SVG — import streamlit.components.v1 al header, no inline
    ...

def _render_platform_table(logs: list) -> None:
    # Tabla agrupada por plataforma
    ...
```
Endpoints: `GET /prisma`, `POST /prisma/filter/year`, `POST /prisma/process`,
`POST /prisma/filter/keywords`, `GET /prisma/documents`, `POST /prisma/filter/manual`

---

## Fase 3 — Enrutador principal

| # | Tarea | Estado |
|---|-------|--------|
| 3.1 | Reescribir `streamlit_app.py` como router puro con despacho por diccionario | ✅ Completado |

**Estructura del enrutador:**
```python
import streamlit as st
from api_client import get, APIError
from components.styles import PREMIUM_CSS
from pages import importer, dashboard, prisma, authors, networks, keywords, copapers, nlp

st.set_page_config(...)
st.markdown(PREMIUM_CSS, unsafe_allow_html=True)

# Sidebar: gestión de proyectos (session_state: active_project, custom_projects)
# Sidebar: navegación

PAGES = {
    "🚀 Importador de Data": importer,
    "📊 Dashboard Analítico": dashboard,
    "📑 Metodología PRISMA": prisma,
    "👤 Métricas por Autor": authors,
    "🕸️ Redes de Colaboración": networks,
    "🔑 Red de Palabras Clave": keywords,
    "📄 Co-Papéis": copapers,
    "🧠 NLP & Clustering": nlp,
}

project_id = st.session_state.get("active_project", "default")
PAGES[menu].render(project_id)
```

---

## Fase 4 — Validación

| # | Prueba | Criterio | Estado |
|---|--------|----------|--------|
| 4.1 | Arrancar app y navegar todas las páginas sin datos | Sin `ImportError` ni traceback visible al usuario | ✅ Completado |
| 4.2 | Navegar con backend apagado | Aparece mensaje amigable del `APIError`, no traceback crudo | ✅ Completado |
| 4.3 | Flujo completo con backend activo | Importar CSV → Dashboard → Grafo → NLP funcionan | ✅ Completado |

---

## Grafo de dependencias

```
Fase 0 (scaffolding)
  └─► Fase 1 (paralela)
        ├── 1.1 styles.py
        ├── 1.2 api_client.py
        ├── 1.3 network.py
        └── 1.4 charts.py
              └─► Fase 2 (secuencial por complejidad)
                    ├── 2.1 importer
                    ├── 2.2 dashboard
                    ├── 2.3 authors
                    ├── 2.4 networks
                    ├── 2.5 keywords
                    ├── 2.6 copapers
                    ├── 2.7 nlp
                    └── 2.8 prisma (última)
                          └─► Fase 3 (enrutador)
                                └─► Fase 4 (validación)
```

---

## Colores Plotly por página (referencia)

| Página | Colores |
|--------|---------|
| Dashboard | `#38bdf8`, `#a855f7`, `#f472b6`, `#34d399`, `#fbbf24` |
| Authors | escala `Viridis` (H-index), `#e879f9` (citas) |
| Networks | nodos `#818cf8`, aristas `rgba(148,163,184,0.3)` |
| Keywords | paleta `_CLUSTER_COLORS` (10 colores por comunidad), aristas con opacidad dinámica por `association_strength` |
| CoPapers | nodos `#fbbf24`, aristas `rgba(251,191,36,0.2)` |
| NLP | `px.colors.qualitative.Set2` |

---

## Plan de Mejoras v2.0 — Iteraciones Post-Refactorización

> Trabajo realizado después de completar la refactorización modular (v1.0).
> Las fases 0–4 anteriores están todas ✅ completadas.

---

### Iteración A — UX y Accesibilidad Visual ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| A.1 | Reemplazar tema oscuro por tema claro (fondo blanco, indigo primario) | `components/styles.py` | ✅ |
| A.2 | Paleta de colores accesible — `PALETTE` + escalas de gradiente | `components/charts.py` | ✅ |
| A.3 | Corrección contraste botones — selectores `button *`, `button p`, `button span` | `components/styles.py` | ✅ |
| A.4 | Botón secundario diferenciado (borde indigo, fondo blanco) | `components/styles.py` | ✅ |
| A.5 | Estado deshabilitado visible (gris claro) | `components/styles.py` | ✅ |

**Causa raíz:** El selector global `p, span, label { color: #334155 }` sobreescribía el texto blanco dentro de los botones. Solución: añadir `button *, button p, button span { color: inherit }` con prioridad.

---

### Iteración B — Dashboard ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| B.1 | Reorganizar en 4 tabs: Producción / Autores & Revistas / Impacto / Red | `views/dashboard.py` | ✅ |
| B.2 | Patrón `session_state` para persistir datos tras clic de botón | `views/dashboard.py` | ✅ |
| B.3 | Estado vacío con guía al flujo PRISMA si no hay corpus incluido | `views/dashboard.py` | ✅ |

---

### Iteración C — Importador ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| C.1 | Guardar plataforma de origen (Scopus/WoS) en lugar de formato (csv) | `src/application/use_cases/import_documents.py` | ✅ |
| C.2 | Conversión explícita `year` a `int` en lectura CSV | `src/infrastructure/adapters/file_readers/__init__.py` | ✅ |
| C.3 | Mensaje de alerta post-carga indicando estado `raw` y ruta PRISMA | `views/importer.py` | ✅ |

---

### Iteración D — PRISMA: Gestión de Fuentes ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| D.1 | Tabla de bases de datos importadas con conteo por estado | `views/prisma.py` | ✅ |
| D.2 | Multiselect para activar/desactivar fuentes antes del cribado | `views/prisma.py` | ✅ |
| D.3 | Default del multiselect refleja estado real (fuentes excluidas aparecen desmarcadas) | `views/prisma.py` | ✅ |
| D.4 | Eliminación permanente de una base de datos con confirmación | `views/prisma.py` | ✅ |
| D.5 | Nuevos endpoints: `GET /import/sources`, `DELETE /import/source`, `POST /prisma/select-sources` | `app/main.py` | ✅ |
| D.6 | Métodos repositorio: `get_sources_summary`, `delete_by_source`, `exclude_by_source`, `restore_source` | `src/infrastructure/adapters/persistence/sqlalchemy_document_repository.py` | ✅ |
| D.7 | Nuevo estado PRISMA: `excluded_source` | `src/domain/value_objects/document_status.py` | ✅ |

---

### Iteración E — PRISMA: Cribado Manual Mejorado ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| E.1 | Mostrar keywords del documento en etapas 4-5 como pills de colores | `views/prisma.py` | ✅ |
| E.2 | Panel global de palabras clave de cribado (inclusión verde / exclusión rojo) | `views/prisma.py` | ✅ |
| E.3 | Resaltado inteligente en keywords y abstract según listas globales | `views/prisma.py` | ✅ |
| E.4 | Traducción automática del abstract al español (deep-translator + Google Translate) | `views/prisma.py` | ✅ |
| E.5 | Mensajes de resultado diferenciados: alerta amarilla si hubo exclusiones, info azul si no hubo cambios | `views/prisma.py` | ✅ |
| E.6 | Campos año mínimo y año máximo explícitos en etapa 1 | `views/prisma.py` | ✅ |
| E.7 | Corrección bug filtro de años: `year=0` ignorado, conversión `int()` forzada | `src/application/use_cases/process_prisma.py` | ✅ |

---

### Iteración F — Navegación y Estructura ✅ Completado

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| F.1 | Renombrar `pages/` → `views/` para evitar interceptación de Streamlit multi-page | `visualizations/views/` | ✅ |
| F.2 | Pantalla de bienvenida como primer estado: seleccionar proyecto existente o crear nuevo | `streamlit_app.py` | ✅ |
| F.3 | Sidebar oculto hasta que el usuario seleccione un proyecto | `streamlit_app.py` | ✅ |
| F.4 | Botón "Cerrar sesión / Cambiar proyecto" en sidebar para volver a pantalla inicial | `streamlit_app.py` | ✅ |

---

### Iteración G — En curso

| # | Tarea | Prioridad | Estado |
|---|-------|-----------|--------|
| G.1 | Persistir palabras clave de cribado en BD por proyecto (no solo session_state) | Media | ⏳ |
| G.2 | Exportar lista de artículos incluidos a CSV/Excel desde dashboard | **Alta** | ⏳ — siguiente |
| G.3 | Filtro de idioma en PRISMA (excluir por `language` del documento) | Baja | ⏳ |
| G.4 | Paginación en cribado manual (mostrar N artículos en lugar de 1 a 1) | Media | ⏳ |
| G.5 | Tests de integración frontend ↔ backend para flujo completo PRISMA | **Alta** | ⏳ — siguiente |
| G.6 | Script de inicio `start.bat` para Windows (✅ creado) y `start.sh` para Linux/Mac | Baja | ✅ `start.bat` hecho |

---

### Iteración H — Mapa Bibliométrico de Palabras Clave ✅ Completado (2026-04-06)

Reemplazo del grafo genérico de keywords por un mapa bibliométrico al estilo VOSviewer.

#### Motivación

El grafo anterior usaba un color único y tamaño proporcional solo al grado, sin información semántica. Un mapa bibliométrico añade:
- Agrupación temática visual (comunidades = clusters de investigación)
- Tamaño de nodo por frecuencia absoluta (importancia del término)
- Grosor/opacidad de arista por fuerza de asociación normalizada (no co-ocurrencias brutas)

#### Cambios en `components/network.py`

| Elemento | Detalle |
|----------|---------|
| `_CLUSTER_COLORS` | Paleta de 10 colores categóricos para clusters |
| `render_bibliometric_keyword_map` | Nueva función: layout spring ponderado, aristas con traza por cluster, nodos por comunidad, etiquetas solo top-N |

**Parámetros de la función:**
```python
render_bibliometric_keyword_map(
    graph_data: dict,         # node_link_data serializado
    title: str,               # Título del mapa
    max_nodes: int = 150,     # Límite de nodos (se conservan los más frecuentes)
    label_top_n: int = 30,    # Keywords con etiqueta visible
) -> None
```

#### Cambios en `views/keywords.py`

| Elemento | Detalle |
|----------|---------|
| Slider `label_top_n` | Controla cuántas etiquetas se muestran (5–60) |
| `render_bibliometric_keyword_map` | Reemplaza `render_network_plotly` |
| Métricas | Agrega contador de clusters a las 3 métricas existentes |
| Expander "Cómo leer este mapa" | Tabla de interpretación visual + fórmula de fuerza de asociación |
| Tabla por clusters | Dos tabs: top keywords globales y desglose por comunidad temática |

#### Cambios en dominio requeridos (ver `PLAN_DE_TRABAJO.md` Fase 5.1)

`NetworkBuilder.create_keyword_network` ahora retorna el grafo con `association_strength` en aristas y `cluster` en nodos — ambos disponibles vía `network_to_dict` / `node_link_data`.

---

## Mapa de archivos actualizado (v2.0)

```
visualizations/
├── streamlit_app.py          # Router + pantalla de bienvenida + sidebar
├── api_client.py             # get(), post_form(), delete() → puerto 8001
├── components/
│   ├── styles.py             # Tema claro — fondo #ffffff, primario #4f46e5
│   ├── charts.py             # PALETTE, SCALE_*, bar/pie/area charts Plotly
│   └── network.py            # render_network_plotly + render_bibliometric_keyword_map
└── views/                    # (antes: pages/ — renombrado para evitar multi-page Streamlit)
    ├── importer.py           # Carga archivos + estado del proyecto
    ├── prisma.py             # Flujo PRISMA completo + fuentes + cribado manual
    ├── dashboard.py          # 9 tabs analíticos
    ├── authors.py            # H-Index y citas por autor
    ├── networks.py           # Red de coautoría
    ├── keywords.py           # Mapa bibliométrico de keywords (clusters + fuerza de asociación)
    ├── copapers.py           # Bibliographic Coupling
    └── nlp.py                # Clustering temático K-Means
```

---

### Iteración I — Correcciones metodológicas en UI ⏳ Pendiente — siguiente prioridad

Cambios de frontend que acompañan a la **Fase 6** del plan de trabajo backend.

| # | Cambio | Archivo | Bloqueado por |
|---|--------|---------|---------------|
| I.1 | Reemplazar KPI `citation_rate` por `median_citations`, `i10_index`, `uncited_pct` | `views/dashboard.py` | Fase 6.1 backend |
| I.2 | Añadir caption/tooltip en h-index: "del corpus analizado, no global" | `views/dashboard.py`, `views/authors.py` | — |
| I.3 | Renombrar tab "Co-Papéis" → "Documentos por Autoría Compartida" + actualizar descripción | `views/dashboard.py`, `views/copapers.py` | — |

---

### Iteración J — Nuevos indicadores bibliométricos ⏳ Pendiente

Cambios de frontend que acompañan a la **Fase 7** del plan de trabajo backend.

| # | Cambio | Archivo | Bloqueado por |
|---|--------|---------|---------------|
| J.1 | Añadir métricas CI, single-author%, multi-author% en tab "Autores & Revistas" | `views/dashboard.py` | Fase 7.1 backend |
| J.2 | Nueva sección Bradford's Law con gráfico log-linear (3 zonas coloreadas) | `views/dashboard.py` | Fase 7.2 backend |
| J.3 | Nueva sección Lotka's Law con gráfico log-log observada vs predicha | `views/authors.py` | Fase 7.3 backend |
| J.4 | Price Index en tab "Impacto Citacional" con gauge o métrica simple | `views/dashboard.py` | Fase 7.4 backend |
| J.5 | Nuevo tab "Mapa Mundial": choropleth Plotly + red países + colaboración internacional | `views/dashboard.py` | Fase 7.5 backend |
| J.6 | Botones `st.download_button` en cada vista para exportar CSV/GraphML | todos los views | Fase 7.6 backend |
| J.7 | Distribución Q1/Q2/Q3/Q4 en tab "Autores & Revistas" con donut chart | `views/dashboard.py` | Fase 7.7 backend |

---

### Iteración K — Mejoras NLP y Keywords ✅ Completada

Cambios de frontend que acompañan a la **Fase 8** del plan de trabajo backend.

| # | Cambio | Archivo | Estado |
|---|--------|---------|--------|
| K.1 | Selector de método NLP: K-Means vs LDA | `views/nlp.py` | ✅ |
| K.2 | Gráfico silhouette score para selección de k óptimo | `views/nlp.py` | ✅ |
| K.3 | Selector `keyword_type`: Author Keywords / Index Keywords / Ambas | `views/keywords.py` | ✅ |

---

### Iteración L — Análisis avanzados ⏳ Pendiente (largo plazo)

| # | Cambio | Archivo | Bloqueado por |
|---|--------|---------|---------------|
| L.1 | Nueva vista o tab: Bibliographic Coupling real | `views/copapers.py` o nuevo view | Fase 9.1 backend |
| L.2 | Nueva vista: Red de Co-citación | nuevo `views/cocitation.py` | Fase 9.2 backend |
| L.3 | Mapa temático (4 cuadrantes centralidad/densidad) en vista keywords | `views/keywords.py` | Fase 9.3 backend |

---

## Mapa de archivos actualizado (v3.0)

```
visualizations/
├── streamlit_app.py          # Router + pantalla de bienvenida + sidebar
├── api_client.py             # get(), post_form(), delete() → puerto 8001
├── components/
│   ├── styles.py             # Tema claro — fondo #ffffff, primario #4f46e5
│   ├── charts.py             # PALETTE, SCALE_*, bar/pie/area charts Plotly
│   └── network.py            # render_network_plotly + render_bibliometric_keyword_map
└── views/
    ├── importer.py           # Carga archivos + estado del proyecto
    ├── prisma.py             # Flujo PRISMA completo + fuentes + cribado manual
    ├── dashboard.py          # 9 tabs analíticos (+ "Mapa Mundial" pendiente → 10)
    ├── authors.py            # H-Index, G-Index, citas, Lotka (pendiente)
    ├── networks.py           # Red de coautoría
    ├── keywords.py           # Mapa bibliométrico VOSviewer-style (+ mapa temático pendiente)
    ├── copapers.py           # Documentos por autoría compartida (renombrar pendiente)
    └── nlp.py                # Clustering K-Means (+ LDA + silhouette pendiente)
```

---

© 2026 BiblioAnalyzer — Plan de trabajo frontend v3.0
