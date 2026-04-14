"""
Página: Mapa Bibliométrico de Palabras Clave — BiblioAnalyzer.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from api_client import get, APIError
from components.network import render_bibliometric_keyword_map


def render(project_id: str, corpus_status: str = "included") -> None:
    col_a, col_b, col_c = st.columns([1, 1, 1])
    with col_a:
        min_kw_edges = st.slider(
            "Mínimo de co-ocurrencias", 1, 10, 2,
            key=f"kw_minedge_{project_id}",
            help="Solo se dibujan pares de keywords que aparecen juntos al menos N veces.",
        )
    with col_b:
        label_top_n = st.slider(
            "Etiquetas visibles (top N)", 5, 60, 25,
            key=f"kw_labels_{project_id}",
            help="Número de keywords más frecuentes que mostrarán su nombre en el mapa.",
        )
    with col_c:
        keyword_type = st.selectbox(
            "Tipo de keywords",
            options=["all", "author", "index"],
            format_func=lambda x: {"all": "Todas (Author + Index)", "author": "Author Keywords", "index": "Index Keywords"}[x],
            key=f"kw_type_{project_id}",
            help="Author Keywords: asignadas por los autores. Index Keywords: asignadas por la base de datos.",
        )

    cache_key = f"keywords_{project_id}_{corpus_status}_{keyword_type}"

    if st.button("Generar Mapa Bibliométrico", key=f"btn_keywords_{project_id}"):
        with st.spinner("Construyendo red de co-ocurrencia y detectando clusters temáticos..."):
            try:
                res = get("network/keywords", params={
                    "project_id":   project_id,
                    "min_edges":    min_kw_edges,
                    "status":       corpus_status,
                    "keyword_type": keyword_type,
                })
                st.session_state[cache_key] = res
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    res = st.session_state.get(cache_key)

    if not res:
        st.info("Pulsa **Generar Mapa Bibliométrico** para construir el mapa.")
        return

    graph_data = res.get("data", {})
    stats      = res.get("stats", {})

    if not graph_data or not graph_data.get("nodes"):
        st.warning("Sin keywords en el corpus seleccionado. Reduce el mínimo de co-ocurrencias o amplía el corpus.")
        return

    # Métricas de red
    if stats:
        nodes_list = graph_data.get("nodes", [])
        clusters = {n.get("cluster", 0) for n in nodes_list}
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Keywords",         stats.get("nodes", 0))
        sc2.metric("Co-ocurrencias",   stats.get("edges", 0))
        sc3.metric("Densidad",         f"{stats.get('density', 0):.4f}")
        sc4.metric("Clusters",         len(clusters))

    # Mapa bibliométrico principal
    render_bibliometric_keyword_map(
        graph_data,
        title="Mapa Bibliométrico de Palabras Clave",
        label_top_n=label_top_n,
    )

    # Leyenda de interpretación
    with st.expander("Cómo leer este mapa"):
        st.markdown(
            """
            | Elemento | Significado |
            |----------|-------------|
            | **Tamaño del nodo** | Frecuencia de aparición de la keyword en el corpus |
            | **Color del nodo** | Cluster temático detectado automáticamente |
            | **Grosor de la arista** | Fuerza de asociación normalizada entre dos keywords |
            | **Opacidad de la arista** | Mayor opacidad = mayor fuerza de co-ocurrencia |
            | **Etiquetas** | Se muestran solo las N keywords más frecuentes |

            La **fuerza de asociación** normaliza las co-ocurrencias por la frecuencia individual:
            `s(i,j) = c_ij / (w_i × w_j)`, donde `c_ij` es el número de documentos en que
            aparecen ambas keywords juntas, y `w_i`, `w_j` son sus frecuencias individuales.
            """
        )

    # Tabla de keywords por cluster
    nodes_list = graph_data.get("nodes", [])
    if nodes_list:
        df_kw = pd.DataFrame(nodes_list)
        rename = {}
        if "id" in df_kw.columns:
            rename["id"] = "Keyword"
        if "weight" in df_kw.columns:
            rename["weight"] = "Frecuencia"
        if "cluster" in df_kw.columns:
            rename["cluster"] = "Cluster"
        df_kw = df_kw.rename(columns=rename)

        if "Cluster" in df_kw.columns:
            df_kw["Cluster"] = df_kw["Cluster"] + 1  # mostrar desde 1
            tab_map, tab_clusters, tab_thematic = st.tabs([
                "Keywords más frecuentes", "Por cluster", "Mapa Temático"
            ])

            with tab_map:
                cols = [c for c in ["Keyword", "Frecuencia", "Cluster"] if c in df_kw.columns]
                st.dataframe(
                    df_kw[cols].sort_values("Frecuencia", ascending=False).head(30),
                    use_container_width=True,
                    hide_index=True,
                )

            with tab_clusters:
                for cluster_id in sorted(df_kw["Cluster"].unique()):
                    sub = df_kw[df_kw["Cluster"] == cluster_id].sort_values("Frecuencia", ascending=False)
                    with st.expander(f"Cluster {cluster_id} — {len(sub)} keywords"):
                        cols = [c for c in ["Keyword", "Frecuencia"] if c in sub.columns]
                        st.dataframe(sub[cols].head(20), use_container_width=True, hide_index=True)

            with tab_thematic:
                _render_thematic_map(project_id, corpus_status, min_kw_edges, keyword_type)

        else:
            cols = [c for c in ["Keyword", "Frecuencia"] if c in df_kw.columns]
            st.subheader("Keywords más frecuentes")
            st.dataframe(
                df_kw[cols].sort_values("Frecuencia", ascending=False).head(30),
                use_container_width=True,
                hide_index=True,
            )


# ── Mapa Temático (Cobo et al., 2011) ─────────────────────────────────────────

_QUADRANT_COLORS = {
    "Motor themes":    "#16a34a",   # verde
    "Niche themes":    "#7c3aed",   # violeta
    "Emerging themes": "#ea580c",   # naranja
    "Basic themes":    "#64748b",   # gris
}

_QUADRANT_DESC = {
    "Motor themes":    "Alta centralidad · Alta densidad — temas maduros y dominantes del área",
    "Niche themes":    "Baja centralidad · Alta densidad — temas especializados o periféricos",
    "Emerging themes": "Alta centralidad · Baja densidad — temas emergentes o en consolidación",
    "Basic themes":    "Baja centralidad · Baja densidad — temas transversales o marginales",
}


def _render_thematic_map(
    project_id: str,
    corpus_status: str,
    min_edges: int,
    keyword_type: str,
) -> None:
    cache_key = f"thematic_{project_id}_{corpus_status}_{min_edges}_{keyword_type}"

    if st.button("Calcular Mapa Temático", key=f"btn_thematic_{project_id}"):
        with st.spinner("Calculando centralidad y densidad por cluster..."):
            try:
                res = get("network/thematic-map", params={
                    "project_id":   project_id,
                    "min_edges":    min_edges,
                    "status":       corpus_status,
                    "keyword_type": keyword_type,
                })
                st.session_state[cache_key] = res.get("data", [])
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                return

    clusters = st.session_state.get(cache_key)

    if clusters is None:
        st.info("Pulsa **Calcular Mapa Temático** para clasificar los clusters por centralidad y densidad.")
        return

    if not clusters:
        st.warning("No hay suficientes clusters para generar el mapa temático (mínimo 2).")
        return

    # ── Scatter plot de cuadrantes ────────────────────────────────────────────
    fig = go.Figure()

    # Líneas de cuadrante (medianas)
    med_c = sorted([c["centrality"] for c in clusters])[len(clusters) // 2]
    med_d = sorted([c["density"]    for c in clusters])[len(clusters) // 2]

    x_range = [0, max(c["centrality"] for c in clusters) * 1.3 or 1]
    y_range = [0, max(c["density"]    for c in clusters) * 1.3 or 1]

    fig.add_shape(type="line", x0=med_c, x1=med_c, y0=y_range[0], y1=y_range[1],
                  line=dict(color="#94a3b8", width=1, dash="dash"))
    fig.add_shape(type="line", x0=x_range[0], x1=x_range[1], y0=med_d, y1=med_d,
                  line=dict(color="#94a3b8", width=1, dash="dash"))

    # Etiquetas de cuadrante
    for label, x, y, xa, ya in [
        ("Motor themes",    x_range[1] * 0.98, y_range[1] * 0.97, "right", "top"),
        ("Niche themes",    x_range[0] + 0.01, y_range[1] * 0.97, "left",  "top"),
        ("Emerging themes", x_range[1] * 0.98, y_range[0] + 0.001,"right", "bottom"),
        ("Basic themes",    x_range[0] + 0.01, y_range[0] + 0.001,"left",  "bottom"),
    ]:
        fig.add_annotation(
            x=x, y=y, text=f"<b>{label}</b>",
            showarrow=False, font=dict(size=10, color=_QUADRANT_COLORS[label]),
            xanchor=xa, yanchor=ya,
        )

    # Burbujas por cluster
    for c in clusters:
        color = _QUADRANT_COLORS.get(c["quadrant"], "#64748b")
        label = f"Cluster {c['cluster']}: {', '.join(c['top_words'][:3])}"
        fig.add_trace(go.Scatter(
            x=[c["centrality"]],
            y=[c["density"]],
            mode="markers+text",
            marker=dict(
                size=max(12, min(c["size"] * 4, 50)),
                color=color,
                opacity=0.8,
                line=dict(color="white", width=1.5),
            ),
            text=[f"C{c['cluster']}"],
            textposition="middle center",
            textfont=dict(color="white", size=9),
            name=label,
            hovertemplate=(
                f"<b>Cluster {c['cluster']}</b><br>"
                f"Cuadrante: {c['quadrant']}<br>"
                f"Centralidad: {c['centrality']:.3f}<br>"
                f"Densidad: {c['density']:.4f}<br>"
                f"Keywords: {c['size']}<br>"
                f"Top: {', '.join(c['top_words'][:4])}"
                "<extra></extra>"
            ),
            showlegend=True,
        ))

    fig.update_layout(
        template="plotly_white",
        plot_bgcolor="#f8fafc",
        paper_bgcolor="#ffffff",
        xaxis_title="Centralidad (relevancia externa)",
        yaxis_title="Densidad (cohesión interna)",
        height=480,
        margin=dict(l=10, r=10, t=20, b=10),
        legend=dict(orientation="v", x=1.01, y=1, xanchor="left"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Tarjetas de cuadrante ─────────────────────────────────────────────────
    st.subheader("Clasificación por cuadrante")
    for quadrant, desc in _QUADRANT_DESC.items():
        members = [c for c in clusters if c["quadrant"] == quadrant]
        if not members:
            continue
        color = _QUADRANT_COLORS[quadrant]
        with st.expander(f"**{quadrant}** — {len(members)} cluster(s)"):
            st.caption(desc)
            for c in members:
                kw_str = " · ".join([f"`{w}`" for w in c["top_words"]])
                st.markdown(
                    f"<div style='background:#f1f5f9;border-radius:6px;padding:8px 12px;margin:4px 0;'>"
                    f"<b style='color:{color}'>Cluster {c['cluster']}</b> "
                    f"({c['size']} keywords) — {kw_str}</div>",
                    unsafe_allow_html=True,
                )

    # ── Tabla resumen ─────────────────────────────────────────────────────────
    with st.expander("Tabla de datos por cluster"):
        rows = [
            {
                "Cluster":      f"Cluster {c['cluster']}",
                "Cuadrante":    c["quadrant"],
                "Keywords":     c["size"],
                "Centralidad":  round(c["centrality"], 3),
                "Densidad":     round(c["density"], 4),
                "Top palabras": ", ".join(c["top_words"][:5]),
            }
            for c in clusters
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.expander("Cómo interpretar el Mapa Temático"):
        st.markdown(
            """
            El **Mapa Temático** (Cobo et al., 2011) clasifica los clusters de keywords
            en 4 cuadrantes según dos dimensiones:

            | Dimensión | Definición |
            |-----------|-----------|
            | **Centralidad** | Suma de co-ocurrencias con keywords de *otros* clusters (relevancia externa/interacción con el campo) |
            | **Densidad** | Co-ocurrencias *internas* normalizadas por pares posibles (cohesión temática interna) |

            El umbral de cada eje es la **mediana** de todos los clusters del corpus.

            | Cuadrante | Interpretación |
            |-----------|---------------|
            | **Motor themes** | Temas maduros y centrales del área de investigación |
            | **Niche themes** | Temas altamente especializados, poco conectados con el resto |
            | **Emerging themes** | Temas en consolidación o declive, aún sin alta cohesión interna |
            | **Basic themes** | Temas generales o transversales, base conceptual del área |

            > Cobo, M.J., et al. (2011). *Science mapping software tools: A review, analysis, and
            > cooperative study among tools*. JASIST, 62(7), 1382–1402.
            """
        )
