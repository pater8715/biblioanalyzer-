"""
Estilos CSS globales — BiblioAnalyzer.

Paleta clara con alto contraste. Evita fondos oscuros que ocultan
los widgets nativos de Streamlit (file uploader, inputs, selects).
"""

# ── Paleta ────────────────────────────────────────────────────────────────────
# Fondo:   blanco / gris muy claro
# Texto:   slate-900  (#0f172a)  — ratio 16:1 sobre blanco
# Primary: indigo-600 (#4f46e5)  — botones, acentos
# Success: emerald-600(#059669)
# Warning: amber-500  (#f59e0b)

PREMIUM_CSS: str = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Tipografía base ─────────────────────────────────────────── */
html, body, [class*="css"], .stApp {
    font-family: 'Inter', system-ui, sans-serif !important;
}

/* ── Fondo principal: blanco puro ────────────────────────────── */
.stApp {
    background-color: #ffffff !important;
    color: #0f172a !important;
}

/* ── Área de contenido ───────────────────────────────────────── */
.main .block-container {
    background-color: #ffffff;
    padding-top: 2rem;
}

/* ── Sidebar: gris muy claro con borde sutil ─────────────────── */
div[data-testid="stSidebar"] {
    background-color: #f8fafc !important;
    border-right: 1px solid #e2e8f0 !important;
}
div[data-testid="stSidebar"] * {
    color: #1e293b !important;
}

/* ── Encabezados ─────────────────────────────────────────────── */
h1 {
    color: #4f46e5 !important;
    font-weight: 700 !important;
    font-size: 2rem !important;
    border-bottom: 3px solid #e0e7ff;
    padding-bottom: 0.5rem;
}
h2, h3 {
    color: #1e293b !important;
    font-weight: 600 !important;
}

/* ── Texto general ───────────────────────────────────────────── */
p, span, label, .stMarkdown {
    color: #334155 !important;
}

/* ── Botones primarios ───────────────────────────────────────── */
.stButton > button {
    background-color: #4f46e5 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    padding: 0.5rem 1.25rem !important;
    transition: background-color 0.2s ease, transform 0.1s ease !important;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.35) !important;
}
/* Forzar color blanco en TODO el contenido del botón */
.stButton > button *,
.stButton > button p,
.stButton > button span,
.stButton > button div {
    color: #ffffff !important;
}
.stButton > button:hover {
    background-color: #4338ca !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.5) !important;
}
.stButton > button:active {
    transform: translateY(0) !important;
}

/* ── Botón secundario (borde, fondo blanco) ──────────────────── */
.stButton > button[kind="secondary"] {
    background-color: #ffffff !important;
    color: #4f46e5 !important;
    border: 2px solid #4f46e5 !important;
    box-shadow: none !important;
}
.stButton > button[kind="secondary"] *,
.stButton > button[kind="secondary"] p,
.stButton > button[kind="secondary"] span {
    color: #4f46e5 !important;
}
.stButton > button[kind="secondary"]:hover {
    background-color: #ede9fe !important;
}

/* ── Botón destructivo ───────────────────────────────────────── */
.stButton > button[kind="primary"] {
    background-color: #dc2626 !important;
    box-shadow: 0 2px 6px rgba(220, 38, 38, 0.35) !important;
}
.stButton > button[kind="primary"] * {
    color: #ffffff !important;
}
.stButton > button[kind="primary"]:hover {
    background-color: #b91c1c !important;
}

/* ── Estado deshabilitado ────────────────────────────────────── */
.stButton > button:disabled,
.stButton > button[disabled] {
    background-color: #e2e8f0 !important;
    color: #94a3b8 !important;
    box-shadow: none !important;
    cursor: not-allowed !important;
}
.stButton > button:disabled *,
.stButton > button[disabled] * {
    color: #94a3b8 !important;
}

/* ── File uploader ────────────────────────────────────────────── */
div[data-testid="stFileUploadDropzone"] {
    background-color: #f0f4ff !important;
    border: 2px dashed #4f46e5 !important;
    border-radius: 12px !important;
    padding: 1.5rem !important;
}
div[data-testid="stFileUploadDropzone"] * {
    color: #3730a3 !important;
}
div[data-testid="stFileUploadDropzone"] button {
    background-color: #4f46e5 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 700 !important;
    padding: 0.4rem 1rem !important;
}
div[data-testid="stFileUploadDropzone"] button *,
div[data-testid="stFileUploadDropzone"] button p,
div[data-testid="stFileUploadDropzone"] button span {
    color: #ffffff !important;
}
div[data-testid="stFileUploadDropzone"] button:hover {
    background-color: #4338ca !important;
}

/* ── Inputs, selectbox, text_input ───────────────────────────── */
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
div[data-baseweb="select"] {
    background-color: #f8fafc !important;
    border: 1.5px solid #cbd5e1 !important;
    border-radius: 8px !important;
    color: #0f172a !important;
}
div[data-baseweb="input"] input:focus,
div[data-baseweb="textarea"] textarea:focus {
    border-color: #4f46e5 !important;
    box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12) !important;
}

/* ── Selectbox dropdown ──────────────────────────────────────── */
div[data-baseweb="popover"] ul {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 8px !important;
}
div[data-baseweb="popover"] li {
    color: #1e293b !important;
}
div[data-baseweb="popover"] li:hover {
    background-color: #e0e7ff !important;
}

/* ── Métricas ────────────────────────────────────────────────── */
div[data-testid="metric-container"] {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
    padding: 1.25rem !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06) !important;
}
div[data-testid="metric-container"] label {
    color: #64748b !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #0f172a !important;
    font-weight: 700 !important;
}

/* ── Tabs ────────────────────────────────────────────────────── */
div[data-testid="stTabs"] {
    border-bottom: 2px solid #e2e8f0;
}
div[data-testid="stTabs"] button[data-baseweb="tab"] {
    color: #64748b !important;
    font-weight: 500 !important;
    border-radius: 6px 6px 0 0 !important;
}
div[data-testid="stTabs"] button[aria-selected="true"] {
    color: #4f46e5 !important;
    border-bottom: 2px solid #4f46e5 !important;
    background-color: #ede9fe !important;
}

/* ── Expanders ───────────────────────────────────────────────── */
div[data-testid="stExpander"] {
    border: 1px solid #e2e8f0 !important;
    border-radius: 10px !important;
    background-color: #f8fafc !important;
    margin-bottom: 0.75rem !important;
}
div[data-testid="stExpander"] summary {
    color: #1e293b !important;
    font-weight: 600 !important;
}

/* ── Alertas ─────────────────────────────────────────────────── */
div[data-testid="stAlert"] {
    border-radius: 10px !important;
}

/* ── Dataframes / tablas ─────────────────────────────────────── */
div[data-testid="stDataFrame"] {
    border: 1px solid #e2e8f0 !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}

/* ── Divisores ───────────────────────────────────────────────── */
hr {
    border-color: #e2e8f0 !important;
    margin: 1.5rem 0 !important;
}

/* ── Tarjeta de recomendación ────────────────────────────────── */
.recommendation-card {
    background-color: #f0f4ff;
    border-left: 4px solid #4f46e5;
    border-radius: 0 8px 8px 0;
    padding: 0.875rem 1rem;
    margin-bottom: 0.625rem;
    color: #1e293b !important;
    font-size: 0.92rem;
    line-height: 1.5;
}

/* ── Slider ──────────────────────────────────────────────────── */
div[data-testid="stSlider"] div[role="slider"] {
    background-color: #4f46e5 !important;
}

/* ── Checkbox / Radio ────────────────────────────────────────── */
div[data-baseweb="checkbox"] span,
div[data-baseweb="radio"] span {
    border-color: #4f46e5 !important;
}

/* ── Spinner ─────────────────────────────────────────────────── */
div[data-testid="stSpinner"] > div {
    border-top-color: #4f46e5 !important;
}
</style>
"""
