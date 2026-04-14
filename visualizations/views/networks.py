"""
Página: Redes de Colaboración (Coautoría) — BiblioAnalyzer.
"""
import pandas as pd
import streamlit as st

from api_client import get, APIError
from components.network import render_network_plotly


def render(project_id: str, corpus_status: str = "included") -> None:
    min_colabs = st.slider(
        "Mínimo de colaboraciones por arista", 1, 10, 1,
        key=f"net_minedge_{project_id}",
    )
    cache_key = f"network_{project_id}_{corpus_status}"

    if st.button("Generar Grafo de Coautoría", key=f"btn_network_{project_id}"):
        with st.spinner("Resolviendo grafo y correlaciones..."):
            try:
                res = get("network", params={
                    "project_id": project_id,
                    "min_edges":  min_colabs,
                    "status":     corpus_status,
                })
                st.session_state[cache_key] = res
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")
                st.session_state.pop(cache_key, None)
                return

    res = st.session_state.get(cache_key)

    if not res:
        st.info("Pulsa **Generar Grafo de Coautoría** para visualizar la red.")
        return

    graph_data = res.get("data", {})
    stats      = res.get("stats", {})

    if not graph_data or not graph_data.get("nodes"):
        st.warning("Sin datos de red para el corpus seleccionado. Prueba con menos filtros o más documentos.")
        return

    if stats:
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Nodos",       stats.get("nodes", 0))
        sc2.metric("Aristas",     stats.get("edges", 0))
        sc3.metric("Densidad",    f"{stats.get('density', 0):.4f}")
        sc4.metric("Componentes", stats.get("components", 0))

    render_network_plotly(graph_data, title="Red de Co-autoría")

    links = graph_data.get("links", [])
    if links:
        st.subheader("Correlación de Co-autoría (Top 20)")
        df_edges = pd.DataFrame([
            {
                "Autor A":          lnk.get("source", ""),
                "Autor B":          lnk.get("target", ""),
                "Co-papers":        lnk.get("weight", 0),
                "Jaccard":          lnk.get("jaccard", 0),
                "Assoc. Strength":  lnk.get("association_strength", 0),
            }
            for lnk in links
        ]).sort_values("Co-papers", ascending=False).head(20)
        st.dataframe(df_edges, use_container_width=True, hide_index=True)
