"""
Página: NLP & Clustering — BiblioAnalyzer.
Soporta K-Means y LDA con selección automática de k óptimo por silhouette score.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from api_client import get, APIError
from components.charts import pie_chart, PALETTE


def render(project_id: str, corpus_status: str = "included") -> None:

    # ── Controles ────────────────────────────────────────────────────────────
    col_method, col_k, col_auto = st.columns([1, 1, 1])

    with col_method:
        method = st.selectbox(
            "Método de clustering",
            ["K-Means (TF-IDF)", "LDA — Latent Dirichlet Allocation"],
            key=f"nlp_method_{project_id}",
            help="K-Means: rápido y determinista. LDA: distribuciones probabilísticas por tópico, más interpretable.",
        )
        method_code = "kmeans" if "K-Means" in method else "lda"

    with col_auto:
        auto_k = st.checkbox(
            "Selección automática de k",
            key=f"nlp_autok_{project_id}",
            help="Calcula el silhouette score para k=2..10 y sugiere el número óptimo de clusters.",
        )

    with col_k:
        num_clusters = st.slider(
            "Número de clusters/tópicos", 2, 15, 5,
            key=f"nlp_clusters_{project_id}",
            disabled=auto_k,
        )

    cache_key      = f"nlp_{project_id}_{corpus_status}"
    cache_key_autok = f"nlp_autok_{project_id}_{corpus_status}"

    col_btn1, col_btn2 = st.columns([2, 1])

    with col_btn1:
        run_btn = st.button("Ejecutar Clustering", key=f"btn_nlp_{project_id}", use_container_width=True)

    with col_btn2:
        autok_btn = st.button(
            "Calcular k óptimo", key=f"btn_autok_{project_id}",
            use_container_width=True,
            disabled=not auto_k,
        )

    # ── Cálculo de k óptimo ──────────────────────────────────────────────────
    if autok_btn and auto_k:
        with st.spinner("Calculando silhouette score para k=2..10..."):
            try:
                res = get("nlp/optimal-k", params={
                    "project_id": project_id,
                    "status":     corpus_status,
                    "max_k":      10,
                })
                st.session_state[cache_key_autok] = res.get("data", {})
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")

    autok_data = st.session_state.get(cache_key_autok)
    if autok_data and autok_data.get("scores"):
        scores = autok_data["scores"]
        optimal_k = autok_data["optimal_k"]
        st.success(f"k óptimo sugerido: **{optimal_k}** (silhouette = {scores.get(str(optimal_k), scores.get(optimal_k, '?'))})")

        ks = sorted(int(k) for k in scores.keys())
        sv = [scores[k] if isinstance(k, int) else scores[str(k)] for k in ks]

        fig_s = go.Figure()
        fig_s.add_trace(go.Scatter(
            x=ks, y=sv, mode="lines+markers",
            line=dict(color=PALETTE["indigo"], width=2),
            marker=dict(size=8, color=[
                "#ef4444" if k == optimal_k else PALETTE["indigo"] for k in ks
            ]),
            hovertemplate="k=%{x}<br>Silhouette=%{y:.4f}<extra></extra>",
        ))
        fig_s.update_layout(
            template="plotly_white", plot_bgcolor="#f8fafc", paper_bgcolor="#ffffff",
            xaxis_title="Número de clusters (k)",
            yaxis_title="Silhouette Score",
            height=250, margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig_s, use_container_width=True)
        st.caption("El punto rojo indica el k con mayor silhouette score. Valores más altos = clusters más separados.")

        # Auto-rellenar el slider con k óptimo
        if auto_k:
            num_clusters = optimal_k

    # ── Ejecutar clustering ──────────────────────────────────────────────────
    if run_btn:
        k_to_use = num_clusters
        with st.spinner(f"Ejecutando {method_code.upper()} con {k_to_use} clusters..."):
            try:
                res = get("nlp/clusters", params={
                    "project_id": project_id,
                    "clusters":   k_to_use,
                    "status":     corpus_status,
                    "method":     method_code,
                })
                st.session_state[cache_key] = res.get("data", {})
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    data = st.session_state.get(cache_key)

    if not data:
        st.info("Configura los parámetros y pulsa **Ejecutar Clustering** para descubrir los temas del corpus.")
        return

    if "error" in data:
        st.error(data["error"])
        return

    summary     = data.get("summary", {})
    assignments = data.get("assignments", {})
    used_method = data.get("method", method_code)

    if not summary:
        st.warning("No se generaron clusters. El corpus puede ser demasiado pequeño o carecer de abstracts.")
        return

    # ── Resultados ───────────────────────────────────────────────────────────
    label = "Tópicos LDA" if used_method == "lda" else "Clusters K-Means"
    st.subheader(f"{label} Descubiertos")

    # Tarjetas de clusters con top palabras
    cols = st.columns(min(len(summary), 3))
    for i, (cluster_name, kws) in enumerate(summary.items()):
        with cols[i % len(cols)]:
            kw_pills = " · ".join([f"`{k}`" for k in kws[:6]])
            st.markdown(
                f"<div style='background:#f1f5f9;border-radius:8px;padding:10px;margin-bottom:8px;'>"
                f"<b>{cluster_name}</b><br>{kw_pills}</div>",
                unsafe_allow_html=True,
            )

    # Distribución de documentos por cluster
    if assignments:
        cluster_counts = pd.Series(list(assignments.values())).value_counts().sort_index()
        df_cl = cluster_counts.reset_index()
        df_cl.columns = ["Cluster", "Documentos"]
        df_cl["Cluster"] = df_cl["Cluster"].apply(lambda x: list(summary.keys())[int(x)] if int(x) < len(summary) else f"Cluster {x+1}")

        st.subheader("Distribución de Documentos")
        col_pie, col_bar = st.columns(2)
        with col_pie:
            st.plotly_chart(
                pie_chart(df_cl, names="Cluster", values="Documentos"),
                use_container_width=True,
            )
        with col_bar:
            fig_b = go.Figure(go.Bar(
                x=df_cl["Documentos"], y=df_cl["Cluster"],
                orientation="h",
                marker_color=PALETTE["indigo"],
            ))
            fig_b.update_layout(
                template="plotly_white", plot_bgcolor="#f8fafc", paper_bgcolor="#ffffff",
                xaxis_title="Documentos", height=300,
                margin=dict(l=10, r=10, t=10, b=10),
                yaxis={"categoryorder": "total ascending"},
            )
            st.plotly_chart(fig_b, use_container_width=True)

    # Distribución probabilística LDA (top 3 tópicos por doc)
    if used_method == "lda" and data.get("doc_topics"):
        with st.expander("Distribución probabilística por documento (LDA)"):
            rows = []
            for dt in data["doc_topics"][:50]:
                top = dt["topics"][0] if dt["topics"] else {}
                rows.append({
                    "Doc ID":         dt["id"],
                    "Tópico dominante": f"Tópico {top.get('topic', '?')}",
                    "Probabilidad":    f"{top.get('probability', 0):.2%}",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.caption("Se muestran los primeros 50 documentos.")
