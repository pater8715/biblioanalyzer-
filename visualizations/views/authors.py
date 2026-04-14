"""
Página: Métricas por Autor — BiblioAnalyzer.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from api_client import get, APIError
from components.charts import bar_chart_h, bar_chart_color_scale


def render(project_id: str, corpus_status: str = "included") -> None:
    top_n = st.slider("Top autores a analizar", 5, 50, 20, key=f"authors_topn_{project_id}")
    cache_key = f"authors_{project_id}_{corpus_status}"

    if st.button("Calcular Índices por Autor", key=f"btn_authors_{project_id}"):
        with st.spinner("Computando H-index y G-index individual..."):
            try:
                res = get("analysis/authors", params={
                    "project_id": project_id,
                    "top_n": top_n,
                    "status": corpus_status,
                })
                st.session_state[cache_key] = res.get("data", {})
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    data = st.session_state.get(cache_key)

    if not data:
        st.info("Pulsa **Calcular Índices por Autor** para generar el análisis.")
        return

    author_idx   = data.get("author_indices", {})
    cites_author = data.get("citations_per_author", {})

    if not author_idx:
        st.warning("No hay datos suficientes en el corpus seleccionado.")
        return

    st.subheader("H-Index y G-Index por Autor")
    st.caption(
        "Índices calculados sobre el corpus analizado, no sobre la producción global del autor. "
        "Un autor con h-index 3 aquí puede tener un h-index global mayor si tiene más publicaciones fuera del corpus."
    )
    rows = [
        {
            "Autor":         author,
            "H-Index":       metrics["h_index"],
            "G-Index":       metrics["g_index"],
            "i10-Index":     metrics.get("i10_index", 0),
            "Papers":        metrics["total_papers"],
            "Citas Totales": metrics["total_citations"],
        }
        for author, metrics in author_idx.items()
    ]
    df_idx = pd.DataFrame(rows)
    st.dataframe(df_idx, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("H-Index por Autor")
        st.plotly_chart(
            bar_chart_color_scale(
                df_idx.sort_values("H-Index", ascending=True),
                x="H-Index", y="Autor", color_col="H-Index", scale="Viridis",
            ),
            use_container_width=True,
        )

    with col2:
        st.subheader("Citas Acumuladas por Autor")
        if cites_author:
            df_ca = pd.Series(cites_author).reset_index()
            df_ca.columns = ["Autor", "Citas"]
            st.plotly_chart(
                bar_chart_h(
                    df_ca.sort_values("Citas", ascending=True),
                    x="Citas", y="Autor", color="#e879f9",
                ),
                use_container_width=True,
            )

    # ── Ley de Lotka ─────────────────────────────────────────────────────────
    lotka = data.get("lotka_distribution", {})
    if lotka:
        st.markdown("---")
        st.subheader("Ley de Lotka — Productividad de Autores")
        lk1, lk2, lk3 = st.columns(3)
        lk1.metric("Total autores",         lotka.get("total_authors", 0))
        lk2.metric("Autores con 1 paper",   lotka.get("single_publication_authors", 0))
        lk3.metric("% 1 paper",             f"{lotka.get('single_publication_pct', 0):.1f}%",
                   help="Lotka (1926) predice que ~60% de los autores publican solo 1 artículo.")

        observed  = lotka.get("observed", [])
        predicted = lotka.get("predicted", [])

        if observed:
            ns_obs  = [d["n"] for d in observed]
            obs_pct = [d["percentage"] for d in observed]
            pred_pct = [d.get("expected_pct", 0) for d in predicted]

            fig_lotka = go.Figure()
            fig_lotka.add_trace(go.Bar(
                x=ns_obs, y=obs_pct,
                name="Distribución observada",
                marker_color="#4f46e5",
                opacity=0.8,
            ))
            fig_lotka.add_trace(go.Scatter(
                x=ns_obs, y=pred_pct,
                name="Predicción Lotka (n⁻²)",
                mode="lines+markers",
                line=dict(color="#ef4444", width=2, dash="dash"),
                marker=dict(size=6),
            ))
            fig_lotka.update_layout(
                template="plotly_white",
                plot_bgcolor="#f8fafc", paper_bgcolor="#ffffff",
                xaxis_title="Número de publicaciones (n)",
                yaxis_title="% de autores",
                legend=dict(orientation="h", y=1.05),
                height=350,
                margin=dict(l=10, r=10, t=40, b=10),
            )
            st.plotly_chart(fig_lotka, use_container_width=True)

        with st.expander("Interpretación"):
            st.markdown(
                """
                La **Ley de Lotka** (1926) establece que el número de autores con *n* publicaciones
                es proporcional a `1/n²`. En la mayoría de disciplinas:
                - ~60% de los autores publican exactamente 1 artículo
                - ~15% publican 2 artículos
                - El resto se distribuye en una cola larga

                Si la barra observada supera la línea predicha para n=1, el área tiene
                **más autores ocasionales** de lo esperado. Si la supera para n alto,
                hay **núcleos de autores prolíficos** que dominan la producción.
                """
            )
