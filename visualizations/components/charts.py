"""
Fábrica de gráficos Plotly — BiblioAnalyzer.

Todas las funciones aplican el tema dark y fondos transparentes
automáticamente. Devuelven Figure — no llaman st.plotly_chart().
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ── Paleta unificada ──────────────────────────────────────────────────────────
# Tonos consistentes: saturación media-alta, luminosidad media → buen contraste
# en fondos oscuros y visualmente armoniosos entre sí.
PALETTE = {
    "blue":    "#60a5fa",   # Tendencias temporales
    "violet":  "#a78bfa",   # Autores / producción
    "emerald": "#34d399",   # Métricas positivas / citas
    "amber":   "#fbbf24",   # Revistas / fuentes
    "rose":    "#fb7185",   # Distribuciones
    "cyan":    "#22d3ee",   # Redes / conexiones
    "indigo":  "#818cf8",   # Alternativo
}

# Secuencia para gráficos multi-categoría
PALETTE_SEQ = list(PALETTE.values())

# Escala secuencial para barras con valor numérico
SCALE_BLUE_VIOLET = ["#1e3a5f", "#2563eb", "#60a5fa", "#a78bfa", "#c4b5fd"]
SCALE_EMERALD     = ["#064e3b", "#059669", "#34d399", "#6ee7b7", "#a7f3d0"]

PLOTLY_LAYOUT_BASE: dict = {
    "template":       "plotly_dark",
    "plot_bgcolor":   "rgba(0,0,0,0)",
    "paper_bgcolor":  "rgba(0,0,0,0)",
    "font":           {"family": "Outfit, sans-serif", "color": "#e2e8f0"},
    "margin":         {"t": 40, "b": 40, "l": 10, "r": 10},
}


def _apply_base(fig: go.Figure, **extra) -> go.Figure:
    fig.update_layout(**PLOTLY_LAYOUT_BASE, **extra)
    return fig


# ── Gráficos de área ──────────────────────────────────────────────────────────

def area_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str = PALETTE["blue"],
    **kwargs,
) -> go.Figure:
    """Área con marcadores y relleno semitransparente."""
    fig = px.area(df, x=x, y=y, markers=True, color_discrete_sequence=[color])
    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    fig.update_traces(
        line=dict(width=2.5),
        marker=dict(size=7),
        fillcolor=f"rgba({r},{g},{b},0.15)",
    )
    return _apply_base(fig, **kwargs)


# ── Gráficos de barras ────────────────────────────────────────────────────────

def bar_chart_h(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str = PALETTE["violet"],
    sort_asc: bool = True,
    **kwargs,
) -> go.Figure:
    """Barras horizontales con color plano."""
    fig = px.bar(df, x=x, y=y, orientation="h", color_discrete_sequence=[color])
    fig.update_traces(marker_line_width=0)
    if sort_asc:
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return _apply_base(fig, **kwargs)


def bar_chart_h_scale(
    df: pd.DataFrame,
    x: str,
    y: str,
    color_col: str = None,
    scale: list = None,
    sort_asc: bool = True,
    **kwargs,
) -> go.Figure:
    """Barras horizontales con escala de color continua (más visual)."""
    color_col = color_col or x
    scale = scale or SCALE_BLUE_VIOLET
    fig = px.bar(
        df, x=x, y=y, orientation="h",
        color=color_col,
        color_continuous_scale=scale,
    )
    fig.update_traces(marker_line_width=0)
    fig.update_layout(coloraxis_showscale=False)
    if sort_asc:
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return _apply_base(fig, **kwargs)


def bar_chart_v(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str = PALETTE["rose"],
    **kwargs,
) -> go.Figure:
    """Barras verticales con color plano."""
    fig = px.bar(df, x=x, y=y, color_discrete_sequence=[color])
    fig.update_traces(marker_line_width=0)
    return _apply_base(fig, **kwargs)


def bar_chart_v_scale(
    df: pd.DataFrame,
    x: str,
    y: str,
    color_col: str = None,
    scale: list = None,
    **kwargs,
) -> go.Figure:
    """Barras verticales con escala de color continua."""
    color_col = color_col or y
    scale = scale or SCALE_EMERALD
    fig = px.bar(
        df, x=x, y=y,
        color=color_col,
        color_continuous_scale=scale,
    )
    fig.update_traces(marker_line_width=0)
    fig.update_layout(coloraxis_showscale=False)
    return _apply_base(fig, **kwargs)


def bar_chart_color_scale(
    df: pd.DataFrame,
    x: str,
    y: str,
    color_col: str,
    scale: str = "Viridis",
    **kwargs,
) -> go.Figure:
    """Barras horizontales con escala de color Plotly nombrada (compatibilidad)."""
    fig = px.bar(
        df, x=x, y=y, orientation="h",
        color=color_col,
        color_continuous_scale=scale,
    )
    fig.update_traces(marker_line_width=0)
    fig.update_layout(coloraxis_showscale=False)
    return _apply_base(fig, **kwargs)


# ── Gráficos de pastel ────────────────────────────────────────────────────────

def pie_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    color_seq: list = None,
    **kwargs,
) -> go.Figure:
    """Pastel con paleta por defecto de la app."""
    color_seq = color_seq or PALETTE_SEQ
    fig = px.pie(df, names=names, values=values, color_discrete_sequence=color_seq,
                 hole=0.35)  # donut más moderno
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _apply_base(fig, **kwargs)
