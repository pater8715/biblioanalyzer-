"""
Renderizado de grafos — BiblioAnalyzer.

Convierte datos node_link_data (NetworkX serializado) en visualizaciones
Plotly interactivas dentro de Streamlit.
"""
import math

import networkx as nx
import plotly.graph_objects as go
import streamlit as st

# Paleta categórica para clusters del mapa bibliométrico
_CLUSTER_COLORS = [
    "#4f46e5",  # indigo
    "#10b981",  # emerald
    "#f59e0b",  # amber
    "#ef4444",  # red
    "#3b82f6",  # blue
    "#8b5cf6",  # violet
    "#ec4899",  # pink
    "#06b6d4",  # cyan
    "#84cc16",  # lime
    "#f97316",  # orange
]


def render_network_plotly(
    graph_data: dict,
    title: str = "Red",
    node_color: str = "#4f46e5",
    edge_color: str = "rgba(100,116,139,0.5)",
    text_color: str = "#1e293b",
    bg_color: str = "#f8fafc",
) -> None:
    """
    Renderiza un grafo (node_link_data) con Plotly dentro de Streamlit.

    Limita la visualización a los 200 nodos de mayor grado para legibilidad.
    Llama st.info() si el grafo está vacío.

    Args:
        graph_data: dict con claves 'nodes' y 'links' (formato node_link_data).
        title:      Título del gráfico.
        node_color: Color hexadecimal de los nodos (default: indigo-600 para tema claro).
        edge_color: Color RGBA de las aristas (default: slate-400 con opacidad).
        text_color: Color del texto de los nodos (default: slate-800 para tema claro).
        bg_color:   Color de fondo del gráfico (default: slate-50).
    """
    nodes = graph_data.get("nodes", [])

    if not nodes:
        st.info("Grafo vacío. Carga más documentos.")
        return

    G = nx.node_link_graph(graph_data)

    if G.number_of_nodes() > 200:
        top_nodes = sorted(G.degree(), key=lambda x: x[1], reverse=True)[:200]
        top_node_ids = [n[0] for n in top_nodes]
        G = G.subgraph(top_node_ids).copy()

    if G.number_of_nodes() == 0:
        st.info("No hay suficientes nodos conectados para visualizar.")
        return

    pos = nx.spring_layout(
        G,
        k=1.5 / math.sqrt(max(G.number_of_nodes(), 1)),
        iterations=50,
        seed=42,
    )

    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(width=1.5, color=edge_color),
        hoverinfo="none",
    )

    node_x = [pos[n][0] for n in G.nodes()]
    node_y = [pos[n][1] for n in G.nodes()]
    node_text = [str(n) for n in G.nodes()]
    node_size = [max(8, min(40, G.degree(n) * 3)) for n in G.nodes()]

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        marker=dict(
            size=node_size,
            color=node_color,
            line=dict(width=2, color="#ffffff"),
            opacity=0.9,
        ),
        text=node_text,
        textposition="top center",
        textfont=dict(size=10, color=text_color, family="Inter, system-ui, sans-serif"),
        hoverinfo="text",
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=16, color="#1e293b", family="Inter, system-ui, sans-serif"),
        ),
        template="plotly_white",
        showlegend=False,
        plot_bgcolor=bg_color,
        paper_bgcolor=bg_color,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=600,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)


def render_bibliometric_keyword_map(
    graph_data: dict,
    title: str = "Mapa Bibliométrico de Palabras Clave",
    max_nodes: int = 150,
    label_top_n: int = 30,
) -> None:
    """
    Renderiza un mapa bibliométrico de co-ocurrencia de palabras clave al estilo VOSviewer.

    - Nodos coloreados por cluster/comunidad temática
    - Tamaño de nodo proporcional a la frecuencia de aparición
    - Grosor y opacidad de aristas proporcionales a la fuerza de asociación
    - Etiquetas visibles solo para los `label_top_n` nodos más frecuentes

    Args:
        graph_data:  dict con formato node_link_data (claves 'nodes' y 'links').
        title:       Título del mapa.
        max_nodes:   Límite de nodos (se conservan los de mayor frecuencia).
        label_top_n: Número de nodos con etiqueta visible.
    """
    nodes = graph_data.get("nodes", [])
    if not nodes:
        st.info("Sin keywords para visualizar. Reduce el mínimo de co-ocurrencias o amplía el corpus.")
        return

    G = nx.node_link_graph(graph_data)

    # Conservar los nodos de mayor frecuencia si supera el límite
    if G.number_of_nodes() > max_nodes:
        top_nodes = sorted(
            G.nodes(data=True),
            key=lambda x: x[1].get("weight", 0),
            reverse=True,
        )[:max_nodes]
        G = G.subgraph([n for n, _ in top_nodes]).copy()

    if G.number_of_nodes() == 0:
        st.info("No hay nodos suficientes para visualizar.")
        return

    # Layout
    k_val = 2.5 / math.sqrt(max(G.number_of_nodes(), 1))
    pos = nx.spring_layout(G, k=k_val, iterations=80, weight="association_strength", seed=42)

    # Índice de keywords con etiqueta visible (top por frecuencia)
    top_label_nodes = {
        n for n, _ in sorted(
            G.nodes(data=True),
            key=lambda x: x[1].get("weight", 0),
            reverse=True,
        )[:label_top_n]
    }

    # Normalización de pesos para escalar tamaño y opacidad
    weights = [G.nodes[n].get("weight", 1) for n in G.nodes()]
    max_w = max(weights) if weights else 1
    min_w = min(weights) if weights else 1

    assoc_values = [d.get("association_strength", 0.0) for _, _, d in G.edges(data=True)]
    max_assoc = max(assoc_values) if assoc_values else 1.0

    # ── Trazas de aristas (una por cluster de color de la arista origen) ─────────
    edge_traces = []
    for u, v, data in G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        assoc = data.get("association_strength", 0.0)
        opacity = 0.15 + 0.60 * (assoc / max_assoc if max_assoc > 0 else 0)
        width = 0.5 + 3.0 * (assoc / max_assoc if max_assoc > 0 else 0)
        co_occ = data.get("weight", 1)

        cluster_u = G.nodes[u].get("cluster", 0)
        color = _CLUSTER_COLORS[cluster_u % len(_CLUSTER_COLORS)]
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)

        edge_traces.append(go.Scatter(
            x=[x0, x1, None],
            y=[y0, y1, None],
            mode="lines",
            line=dict(width=width, color=f"rgba({r},{g},{b},{opacity:.2f})"),
            hoverinfo="text",
            hovertext=f"{u} — {v}<br>Co-ocurrencias: {co_occ}<br>Fuerza asociación: {assoc:.4f}",
            showlegend=False,
        ))

    # ── Trazas de nodos por cluster ───────────────────────────────────────────────
    clusters = sorted({G.nodes[n].get("cluster", 0) for n in G.nodes()})
    node_traces = []

    for cluster_id in clusters:
        cluster_nodes = [n for n in G.nodes() if G.nodes[n].get("cluster", 0) == cluster_id]
        color = _CLUSTER_COLORS[cluster_id % len(_CLUSTER_COLORS)]

        node_x, node_y, node_text, node_labels, node_sizes, hover_texts = [], [], [], [], [], []
        for n in cluster_nodes:
            x, y = pos[n]
            freq = G.nodes[n].get("weight", 1)
            degree = G.degree(n)
            # Tamaño: entre 8 y 45 px, escalado por frecuencia
            size = 8 + 37 * ((freq - min_w) / (max_w - min_w) if max_w > min_w else 0)

            node_x.append(x)
            node_y.append(y)
            node_text.append(n if n in top_label_nodes else "")
            node_labels.append(n)
            node_sizes.append(size)
            hover_texts.append(
                f"<b>{n}</b><br>Frecuencia: {freq}<br>Conexiones: {degree}<br>Cluster: {cluster_id + 1}"
            )

        node_traces.append(go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            name=f"Cluster {cluster_id + 1}",
            marker=dict(
                size=node_sizes,
                color=color,
                line=dict(width=1.5, color="#ffffff"),
                opacity=0.92,
            ),
            text=node_text,
            textposition="top center",
            textfont=dict(size=9, color="#1e293b", family="Inter, system-ui, sans-serif"),
            hovertext=hover_texts,
            hoverinfo="text",
        ))

    fig = go.Figure(data=edge_traces + node_traces)
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=16, color="#1e293b", family="Inter, system-ui, sans-serif"),
            x=0.5,
            xanchor="center",
        ),
        template="plotly_white",
        plot_bgcolor="#f8fafc",
        paper_bgcolor="#ffffff",
        showlegend=True,
        legend=dict(
            title=dict(text="Clusters temáticos", font=dict(size=11, color="#475569")),
            font=dict(size=10, color="#334155"),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="#e2e8f0",
            borderwidth=1,
        ),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=680,
        margin=dict(l=20, r=20, t=60, b=20),
        hovermode="closest",
    )

    st.plotly_chart(fig, use_container_width=True)
