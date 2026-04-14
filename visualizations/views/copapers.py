"""
Página: Análisis de Relaciones entre Documentos — BiblioAnalyzer.

Incluye tres tipos de análisis:
  1. Autoría Compartida: documentos con N autores en común
  2. Bibliographic Coupling (Kessler 1963): documentos con referencias compartidas
  3. Co-citación (Small 1973): referencias citadas conjuntamente
"""
import streamlit as st

from api_client import get, APIError
from components.network import render_network_plotly, render_bibliometric_keyword_map


def render(project_id: str, corpus_status: str = "included") -> None:
    tab_coauthorship, tab_bib_coupling, tab_cocitation = st.tabs([
        "Autoría Compartida",
        "Bibliographic Coupling",
        "Co-citación",
    ])

    with tab_coauthorship:
        _render_coauthorship(project_id, corpus_status)

    with tab_bib_coupling:
        _render_bibliographic_coupling(project_id, corpus_status)

    with tab_cocitation:
        _render_cocitation(project_id, corpus_status)


# ── Autoría Compartida ────────────────────────────────────────────────────────

def _render_coauthorship(project_id: str, corpus_status: str) -> None:
    st.caption(
        "Documentos vinculados por autores en común. "
        "Dos documentos se conectan si comparten al menos N autores."
    )
    min_shared = st.slider(
        "Mínimo de autores compartidos", 1, 5, 2,
        key=f"cp_minshared_{project_id}",
    )
    cache_key = f"copapers_{project_id}_{corpus_status}"

    if st.button("Generar Red", key=f"btn_copapers_{project_id}"):
        with st.spinner("Analizando vínculos entre documentos..."):
            try:
                res = get("network/copapers", params={
                    "project_id": project_id,
                    "min_shared": min_shared,
                    "status":     corpus_status,
                })
                st.session_state[cache_key] = res
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    res = st.session_state.get(cache_key)

    if not res:
        st.info("Pulsa **Generar Red** para visualizar los documentos vinculados por autoría compartida.")
        return

    graph_data = res.get("data", {})
    stats      = res.get("stats", {})

    if not graph_data or not graph_data.get("nodes"):
        st.warning("Sin vínculos encontrados. Reduce el mínimo de autores compartidos o amplía el corpus.")
        return

    if stats:
        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Documentos Vinculados", stats.get("nodes", 0))
        sc2.metric("Conexiones",            stats.get("edges", 0))
        sc3.metric("Densidad",              f"{stats.get('density', 0):.6f}")

    render_network_plotly(
        graph_data,
        title="Red de Documentos por Autoría Compartida",
        node_color="#fbbf24",
        edge_color="rgba(251,191,36,0.2)",
    )

    with st.expander("Nota metodológica"):
        st.markdown(
            """
            Esta red conecta **documentos** (no autores) que comparten al menos N firmantes en común.
            Permite identificar grupos de artículos producidos por los mismos equipos de investigación.

            **Diferencia con Bibliographic Coupling** (Kessler, 1963): el acoplamiento bibliográfico
            conecta documentos que citan las mismas referencias (similitud intelectual), mientras que
            esta red conecta documentos por autoría (similitud de equipo).
            """
        )


# ── Bibliographic Coupling ────────────────────────────────────────────────────

def _render_bibliographic_coupling(project_id: str, corpus_status: str) -> None:
    st.caption(
        "Bibliographic Coupling (Kessler, 1963): dos documentos se acoplan si citan las mismas "
        "referencias. La similitud se mide con el índice de Jaccard."
    )

    col_a, col_b = st.columns(2)
    with col_a:
        min_shared = st.slider(
            "Mínimo de referencias compartidas", 1, 10, 2,
            key=f"bc_minshared_{project_id}",
            help="Número mínimo de referencias en común para crear una arista.",
        )
    with col_b:
        label_top_n = st.slider(
            "Etiquetas visibles (top N)", 5, 50, 20,
            key=f"bc_labels_{project_id}",
        )

    cache_key = f"bibcoupling_{project_id}_{corpus_status}_{min_shared}"

    if st.button("Generar Red de Acoplamiento", key=f"btn_bc_{project_id}"):
        with st.spinner("Calculando referencias compartidas entre documentos..."):
            try:
                res = get("network/bibliographic-coupling", params={
                    "project_id": project_id,
                    "min_shared": min_shared,
                    "status":     corpus_status,
                })
                st.session_state[cache_key] = res
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    res = st.session_state.get(cache_key)

    if not res:
        st.info(
            "Pulsa **Generar Red de Acoplamiento** para construir la red.\n\n"
            "> Requiere que el corpus contenga el campo **References** (Scopus CSV) "
            "o **Cited References** (WoS RIS)."
        )
        return

    if not res.get("has_references", True):
        st.warning(res.get("message", "El corpus no contiene referencias bibliográficas."))
        with st.expander("Cómo añadir referencias"):
            st.markdown(
                """
                Para habilitar Bibliographic Coupling y Co-citación, importa archivos que incluyan
                el campo de referencias completo:

                | Fuente | Formato | Campo |
                |--------|---------|-------|
                | **Scopus** | CSV | Columna `References` (exportar con "Include references") |
                | **Web of Science** | RIS | Tag `CR` (Cited References) |
                | **Scopus** | RIS | Tag `N1` o `UR` con las referencias |
                """
            )
        return

    graph_data = res.get("data", {})
    stats      = res.get("stats", {})

    if not graph_data or not graph_data.get("nodes"):
        st.warning("Sin pares acoplados. Reduce el mínimo de referencias compartidas.")
        return

    if stats:
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Documentos",  stats.get("nodes", 0))
        sc2.metric("Acoplamientos", stats.get("edges", 0))
        sc3.metric("Densidad",    f"{stats.get('density', 0):.4f}")
        sc4.metric("Componentes", stats.get("components", 0))

    render_bibliometric_keyword_map(
        graph_data,
        title="Red de Bibliographic Coupling",
        label_top_n=label_top_n,
    )

    with st.expander("Interpretación — Bibliographic Coupling"):
        st.markdown(
            """
            **Bibliographic Coupling** (Kessler, 1963) conecta documentos que citan las mismas
            referencias bibliográficas. Cuantas más referencias en común, más similares son
            intelectualmente.

            | Elemento | Significado |
            |----------|-------------|
            | **Tamaño del nodo** | Número de referencias en el documento |
            | **Color del nodo** | Cluster de similitud (comunidades de Louvain) |
            | **Grosor de arista** | Índice de Jaccard: `|refs_A ∩ refs_B| / |refs_A ∪ refs_B|` |

            > Kessler, M.M. (1963). *Bibliographic coupling between scientific papers*.
            > American Documentation, 14(1), 10–25.
            """
        )


# ── Co-citación ───────────────────────────────────────────────────────────────

def _render_cocitation(project_id: str, corpus_status: str) -> None:
    st.caption(
        "Co-citación (Small, 1973): dos referencias son co-citadas si aparecen juntas "
        "en la lista de referencias de múltiples documentos del corpus."
    )

    col_a, col_b = st.columns(2)
    with col_a:
        min_cocit = st.slider(
            "Mínimo de co-citas", 2, 10, 2,
            key=f"cocit_min_{project_id}",
            help="Número mínimo de documentos que deben citar ambas referencias juntas.",
        )
    with col_b:
        label_top_n = st.slider(
            "Etiquetas visibles (top N)", 5, 50, 20,
            key=f"cocit_labels_{project_id}",
        )

    cache_key = f"cocitation_{project_id}_{corpus_status}_{min_cocit}"

    if st.button("Generar Red de Co-citación", key=f"btn_cocit_{project_id}"):
        with st.spinner("Calculando co-citas entre referencias..."):
            try:
                res = get("network/cocitation", params={
                    "project_id":     project_id,
                    "min_cocitations": min_cocit,
                    "status":         corpus_status,
                })
                st.session_state[cache_key] = res
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    res = st.session_state.get(cache_key)

    if not res:
        st.info(
            "Pulsa **Generar Red de Co-citación** para construir la red.\n\n"
            "> Requiere que el corpus contenga el campo **References** (Scopus CSV) "
            "o **Cited References** (WoS RIS)."
        )
        return

    if not res.get("has_references", True):
        st.warning(res.get("message", "El corpus no contiene referencias bibliográficas."))
        return

    graph_data = res.get("data", {})
    stats      = res.get("stats", {})

    if not graph_data or not graph_data.get("nodes"):
        st.warning("Sin pares co-citados. Reduce el mínimo de co-citas.")
        return

    if stats:
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Referencias",  stats.get("nodes", 0))
        sc2.metric("Co-citas",     stats.get("edges", 0))
        sc3.metric("Densidad",     f"{stats.get('density', 0):.4f}")
        sc4.metric("Clusters",     stats.get("components", 0))

    render_bibliometric_keyword_map(
        graph_data,
        title="Red de Co-citación",
        label_top_n=label_top_n,
    )

    with st.expander("Interpretación — Co-citación"):
        st.markdown(
            """
            **Co-citación** (Small, 1973) conecta referencias bibliográficas que son
            citadas juntas frecuentemente. Revela las **bases intelectuales** del campo
            y cómo se agrupan las corrientes teóricas.

            | Elemento | Significado |
            |----------|-------------|
            | **Tamaño del nodo** | Frecuencia total de citas de esa referencia en el corpus |
            | **Color del nodo** | Corriente intelectual (cluster detectado automáticamente) |
            | **Grosor de arista** | Fuerza de asociación: `s(i,j) = c_ij / (c_i × c_j)` |

            A diferencia del Bibliographic Coupling (que analiza *documentos del corpus*),
            la co-citación analiza las *referencias externas* citadas por esos documentos.

            > Small, H. (1973). *Co-citation in the scientific literature: A new measure of
            > the relationship between two documents*. JASIST, 24(4), 265–269.
            """
        )
