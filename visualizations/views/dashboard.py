"""
Página: Dashboard Analítico — BiblioAnalyzer.
Integra todas las secciones de análisis en un único panel con tabs.
"""
import pandas as pd
import streamlit as st

import io
import requests

from api_client import get, APIError, API_URL
from components.charts import (
    PALETTE, area_chart,
    bar_chart_h, bar_chart_h_scale,
    bar_chart_v, bar_chart_v_scale,
)
from views import authors, networks, keywords, copapers, nlp

_CORPUS_OPTIONS = {
    "Corpus cribado — solo incluidos (post-PRISMA)": "included",
    "Todo el corpus — sin filtrar por estado":        "all",
    "Sin cribar — solo documentos raw":               "raw",
}


def render(project_id: str) -> None:
    st.header(f"Dashboard Bibliométrico · {project_id}")

    # ── Selector de corpus (aplica a tabs 1-4) ────────────────────────────────
    col_sel, col_btn = st.columns([3, 1])
    with col_sel:
        corpus_label = st.selectbox(
            "Corpus a analizar (tabs bibliométricos)",
            list(_CORPUS_OPTIONS.keys()),
            key=f"corpus_mode_{project_id}",
        )
    corpus_status = _CORPUS_OPTIONS[corpus_label]
    cache_key = f"dashboard_{project_id}_{corpus_status}"

    with col_btn:
        st.markdown("<div style='padding-top:1.9rem;'>", unsafe_allow_html=True)
        refresh = st.button("🔄 Generar", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    if refresh:
        with st.spinner("Computando indicadores bibliométricos..."):
            try:
                res = get("analysis", params={
                    "project_id": project_id,
                    "limit": 5000,
                    "status": corpus_status,
                })
                st.session_state[cache_key] = res.get("data", {})
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    data = st.session_state.get(cache_key)

    # ── Tabs ──────────────────────────────────────────────────────────────────
    (tab1, tab2, tab3, tab4,
     tab5, tab6, tab7, tab8, tab9) = st.tabs([
        "📅 Producción Temporal",
        "👥 Autores & Revistas",
        "📊 Impacto Citacional",
        "🌐 Red de Coautoría",
        "👤 Métricas por Autor",
        "🕸️ Redes de Colaboración",
        "🔑 Red de Palabras Clave",
        "📄 Autoría Compartida",
        "🧠 NLP & Clustering",
    ])

    # ── Tabs bibliométricos (dependen del corpus selector) ────────────────────
    with tab1:
        if not data:
            _render_empty_state(project_id, corpus_status)
        else:
            _render_kpis(data, data.get("impact_indicators", {}))
            _render_recommendations(data)
            _render_production(data)

    with tab2:
        if not data:
            _render_empty_state(project_id, corpus_status)
        else:
            _render_authors_journals(data, project_id=project_id, corpus_status=corpus_status)

    with tab3:
        if not data:
            _render_empty_state(project_id, corpus_status)
        else:
            _render_citations(data)

    with tab4:
        if not data:
            _render_empty_state(project_id, corpus_status)
        else:
            _render_network(data)

    # ── Tabs de análisis avanzado (usan el mismo corpus selector) ────────────
    with tab5:
        authors.render(project_id, corpus_status=corpus_status)

    with tab6:
        networks.render(project_id, corpus_status=corpus_status)

    with tab7:
        keywords.render(project_id, corpus_status=corpus_status)

    with tab8:
        copapers.render(project_id, corpus_status=corpus_status)

    with tab9:
        nlp.render(project_id, corpus_status=corpus_status)


# ─── Secciones privadas ───────────────────────────────────────────────────────

def _render_empty_state(project_id: str, corpus_status: str = "included") -> None:
    try:
        prisma_res = get("prisma", params={"project_id": project_id})
        summary    = prisma_res.get("summary", {})
        identified = summary.get("identified", 0)
        raw        = summary.get("steps", {}).get("raw", 0)
        included   = summary.get("included", 0)

        if identified == 0:
            st.info("📂 No hay documentos importados. Ve al **🚀 Importador** para cargar archivos.")
        elif corpus_status == "included" and included == 0 and raw > 0:
            st.warning(
                f"⚠️ Hay **{identified} documentos** pero ninguno con estado `included`. "
                f"Quedan **{raw} pendientes** de cribado. "
                "Ve a **📑 PRISMA** o cambia el corpus a **'Todo el corpus'**."
            )
        elif corpus_status == "raw" and raw == 0:
            st.info("No hay documentos en estado `raw`. Todos fueron procesados por PRISMA.")
        else:
            st.info("Pulsa **🔄 Generar** para cargar el reporte.")
    except APIError:
        st.info("Pulsa **🔄 Generar** para cargar el reporte.")


def _render_kpis(data: dict, impact: dict) -> None:
    # Fila 1: indicadores principales
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("📄 Documentos",       data.get("total_documents", 0))
    c2.metric("💬 Citas Totales",    impact.get("total_citations", 0))
    c3.metric("🏅 H-Index",          impact.get("h_index", 0),
              help="H-index del corpus analizado — no es el h-index global del área ni de los autores.")
    c4.metric("🏆 G-Index",          impact.get("g_index", 0))
    c5.metric("🔟 i10-Index",        impact.get("i10_index", 0),
              help="Documentos con 10 o más citas.")

    # Fila 2: indicadores de distribución citacional
    d1, d2, d3, d4, d5 = st.columns(5)
    d1.metric("📈 Media de Citas",   f"{impact.get('average_citations', 0):.2f}")
    d2.metric("📊 Mediana de Citas", f"{impact.get('median_citations', 0):.2f}",
              help="Más representativa que la media en distribuciones asimétricas (ley de Price).")
    d3.metric("🔇 Sin Citar",        impact.get("uncited_documents", 0))
    d4.metric("📉 % Sin Citar",      f"{impact.get('uncited_percentage', 0):.1f}%")
    d5.metric("", "")  # espaciador


def _render_recommendations(data: dict) -> None:
    recs = data.get("recommendations", [])
    if not recs:
        return
    with st.expander("🤖 Recomendaciones de Análisis", expanded=False):
        cols = st.columns(min(len(recs), 2))
        for i, rec in enumerate(recs):
            with cols[i % 2]:
                st.markdown(f'<div class="recommendation-card">{rec}</div>', unsafe_allow_html=True)


def _render_production(data: dict) -> None:
    yearly = data.get("yearly_distribution", {})
    if not yearly:
        st.info("Sin datos de distribución temporal.")
        return

    df_y = pd.Series(yearly).reset_index()
    df_y.columns = ["Año", "Publicaciones"]
    df_y = df_y.sort_values("Año")

    st.subheader("Evolución Anual de Publicaciones")
    st.plotly_chart(
        area_chart(df_y, "Año", "Publicaciones", color=PALETTE["blue"], height=350),
        use_container_width=True,
    )

    if len(df_y) > 1:
        peak_year = df_y.loc[df_y["Publicaciones"].idxmax(), "Año"]
        peak_val  = df_y["Publicaciones"].max()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Año más productivo",    str(int(peak_year)))
        m2.metric("Publicaciones ese año", int(peak_val))
        m3.metric("Total en el período",   int(df_y["Publicaciones"].sum()))
        m4.metric("Promedio anual",         f"{df_y['Publicaciones'].mean():.1f}")


def _render_authors_journals(data: dict, project_id: str = "", corpus_status: str = "included") -> None:
    # ── Índice de Colaboración ────────────────────────────────────────────────
    collab = data.get("collaboration_index", {})
    if collab:
        st.subheader("Índice de Colaboración")
        cc1, cc2, cc3, cc4 = st.columns(4)
        cc1.metric("Promedio autores/doc", f"{collab.get('collaboration_index', 0):.2f}",
                   help="Índice de Colaboración (IC): número medio de autores por documento.")
        cc2.metric("% Autor único",        f"{collab.get('single_author_pct', 0):.1f}%")
        cc3.metric("% Multi-autor",        f"{collab.get('multi_author_pct', 0):.1f}%")
        cc4.metric("Máx. autores en doc",  collab.get("max_authors_in_doc", 0))
        st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top Autores por Publicaciones")
        top_auth = data.get("top_authors", {})
        if top_auth:
            df_a = pd.Series(top_auth).reset_index()
            df_a.columns = ["Autor", "Publicaciones"]
            st.plotly_chart(
                bar_chart_h_scale(df_a, "Publicaciones", "Autor",
                                  color_col="Publicaciones", height=420),
                use_container_width=True,
            )
        else:
            st.info("Sin datos de autores.")

    with col2:
        st.subheader("Top Revistas por Publicaciones")
        top_journals = data.get("top_journals", {})
        if top_journals:
            df_j = pd.Series(top_journals).reset_index()
            df_j.columns = ["Revista", "Publicaciones"]
            st.plotly_chart(
                bar_chart_h_scale(df_j, "Publicaciones", "Revista",
                                  color_col="Publicaciones",
                                  scale=["#1c3d2e", "#15803d", "#22c55e", "#86efac", "#bbf7d0"],
                                  height=420),
                use_container_width=True,
            )
        else:
            st.info("Sin datos de revistas.")

    # ── Cuartiles SJR ────────────────────────────────────────────────────────
    jq = data.get("journal_quartiles", {})
    if jq and jq.get("distribution"):
        st.markdown("---")
        st.subheader("Distribución por Cuartiles SJR")
        dist = jq["distribution"]
        total_docs = sum(dist.values())

        qc1, qc2, qc3, qc4, qc5 = st.columns(5)
        qc1.metric("Q1", dist.get("Q1", 0),
                   help="Revistas en el 25% superior de su categoría según SCImago.")
        qc2.metric("Q2", dist.get("Q2", 0))
        qc3.metric("Q3", dist.get("Q3", 0))
        qc4.metric("Q4", dist.get("Q4", 0))
        qc5.metric("Sin clasificar", dist.get("unknown", 0),
                   help="Revistas no encontradas en el SJR 2024.")
        st.caption(f"Cobertura SCImago: {jq.get('coverage_pct', 0):.1f}% de las {jq.get('total_journals', 0)} revistas del corpus")

        import plotly.express as px
        # Donut de documentos por cuartil
        q_labels = [k for k in ["Q1", "Q2", "Q3", "Q4", "unknown"] if dist.get(k, 0) > 0]
        q_values = [dist[k] for k in q_labels]
        q_colors = {"Q1": "#4f46e5", "Q2": "#10b981", "Q3": "#f59e0b", "Q4": "#ef4444", "unknown": "#94a3b8"}
        fig_q = px.pie(
            names=q_labels, values=q_values,
            color=q_labels,
            color_discrete_map=q_colors,
            hole=0.45,
            height=320,
        )
        fig_q.update_traces(textinfo="percent+label", textfont_size=12)
        fig_q.update_layout(
            template="plotly_white", plot_bgcolor="#f8fafc", paper_bgcolor="#ffffff",
            showlegend=True, margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig_q, use_container_width=True)

        # Top revistas Q1
        top_q1 = jq.get("top_q1", [])
        if top_q1:
            with st.expander("Top revistas Q1 del corpus (por SJR)"):
                df_q1 = pd.DataFrame(top_q1)[["journal", "count", "sjr"]]
                df_q1.columns = ["Revista", "Documentos", "SJR"]
                st.dataframe(df_q1, use_container_width=True, hide_index=True)

    # ── Bradford's Law ────────────────────────────────────────────────────────
    bradford = data.get("bradford_zones", {})
    if bradford:
        st.markdown("---")
        st.subheader("Ley de Bradford — Núcleo de Revistas")
        bz = bradford.get("zones", {})
        b1, b2, b3, b4 = st.columns(4)
        b1.metric("Zonas", "3")
        b2.metric("Zona 1 (núcleo)",  f"{bz.get('zone_1', {}).get('journal_count', 0)} revistas")
        b3.metric("Zona 2",           f"{bz.get('zone_2', {}).get('journal_count', 0)} revistas")
        b4.metric("Multiplicador Bradford", bradford.get("bradford_multiplier", 0))

        # Gráfico de zonas
        zone_rows = []
        colors_bradford = {"Zona 1 — Núcleo": "#4f46e5", "Zona 2": "#10b981", "Zona 3 — Cola": "#f59e0b"}
        for zone_key, label in [("zone_1", "Zona 1 — Núcleo"), ("zone_2", "Zona 2"), ("zone_3", "Zona 3 — Cola")]:
            for j in bz.get(zone_key, {}).get("journals", [])[:15]:
                zone_rows.append({"Revista": j["journal"][:45], "Documentos": j["count"], "Zona": label})

        if zone_rows:
            import plotly.express as px
            df_brad = pd.DataFrame(zone_rows)
            fig_b = px.bar(
                df_brad, x="Documentos", y="Revista", orientation="h",
                color="Zona",
                color_discrete_map=colors_bradford,
                height=max(300, len(zone_rows) * 22),
            )
            fig_b.update_layout(
                template="plotly_white", plot_bgcolor="#f8fafc", paper_bgcolor="#ffffff",
                yaxis={"categoryorder": "total ascending"},
                margin=dict(l=10, r=10, t=30, b=10),
                legend=dict(orientation="h", y=1.05),
            )
            st.plotly_chart(fig_b, use_container_width=True)

        core = bradford.get("core_journals", [])
        if core:
            with st.expander(f"Revistas del núcleo (Zona 1) — {len(core)} revistas"):
                st.write(", ".join(core))

    # ── Exportación ───────────────────────────────────────────────────────────
    if project_id:
        st.markdown("---")
        st.subheader("Exportar Datos")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            try:
                resp = requests.get(
                    f"{API_URL}/export/documents",
                    params={"project_id": project_id, "status": corpus_status},
                    timeout=30,
                )
                if resp.status_code == 200:
                    st.download_button(
                        "⬇ Documentos (CSV)",
                        data=resp.content,
                        file_name=f"documents_{project_id}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
            except Exception:
                st.caption("Exportación no disponible")
        with ex2:
            try:
                resp = requests.get(
                    f"{API_URL}/export/authors",
                    params={"project_id": project_id, "status": corpus_status},
                    timeout=30,
                )
                if resp.status_code == 200:
                    st.download_button(
                        "⬇ Autores (CSV)",
                        data=resp.content,
                        file_name=f"authors_{project_id}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
            except Exception:
                st.caption("Exportación no disponible")
        with ex3:
            try:
                resp = requests.get(
                    f"{API_URL}/export/prisma-summary",
                    params={"project_id": project_id},
                    timeout=30,
                )
                if resp.status_code == 200:
                    st.download_button(
                        "⬇ Resumen PRISMA (CSV)",
                        data=resp.content,
                        file_name=f"prisma_{project_id}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
            except Exception:
                st.caption("Exportación no disponible")


def _render_citations(data: dict) -> None:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Distribución de Citaciones por Rango")
        cite_dist = data.get("citation_distribution", {})
        if cite_dist:
            df_cd = pd.Series(cite_dist).reset_index()
            df_cd.columns = ["Rango", "Documentos"]
            st.plotly_chart(
                bar_chart_v_scale(df_cd, "Rango", "Documentos",
                                  color_col="Documentos",
                                  scale=["#1e1b4b", "#4338ca", "#818cf8", "#c7d2fe"],
                                  height=350),
                use_container_width=True,
            )
        else:
            st.info("Sin datos de distribución.")

    with col2:
        st.subheader("Citas Recibidas por Año de Publicación")
        yearly_cites = data.get("yearly_citations", {})
        if yearly_cites:
            df_yc = pd.Series(yearly_cites).reset_index()
            df_yc.columns = ["Año", "Citas"]
            df_yc = df_yc.sort_values("Año")
            st.plotly_chart(
                bar_chart_v_scale(df_yc, "Año", "Citas",
                                  color_col="Citas",
                                  scale=["#1c3d2e", "#059669", "#34d399", "#a7f3d0"],
                                  height=350),
                use_container_width=True,
            )
        else:
            st.info("Sin datos de citas por año.")


def _render_network(data: dict) -> None:
    net_stats = data.get("network_stats", {})
    if not net_stats or net_stats.get("nodes", 0) == 0:
        st.info("Sin datos de red. Ve a la tab **🕸️ Redes de Colaboración** para generarla.")
        return

    st.subheader("Indicadores de Red de Coautoría")
    n1, n2, n3, n4 = st.columns(4)
    n1.metric("👤 Autores (nodos)",  net_stats.get("nodes", 0))
    n2.metric("🔗 Colaboraciones",   net_stats.get("edges", 0))
    n3.metric("📐 Densidad de red",  f"{net_stats.get('density', 0):.4f}")
    n4.metric("🧩 Componentes",      net_stats.get("components", 0))

    density = net_stats.get("density", 0)
    st.markdown("---")
    if density < 0.05:
        st.info("🔵 Red dispersa: los autores colaboran en grupos pequeños o aislados.")
    elif density < 0.2:
        st.success("🟢 Red moderada: hay colaboración cruzada entre varios grupos.")
    else:
        st.success("🟢 Red densa: alta integración y colaboración entre autores.")
