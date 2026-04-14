"""
BiblioAnalyzer — Enrutador principal (Frontend)

Flujo:
  1. Si no hay proyecto activo → pantalla de bienvenida (seleccionar o crear).
  2. Si hay proyecto activo → sidebar con navegación + despacho a la página.
"""
import streamlit as st

from api_client import get, APIError
from components.styles import PREMIUM_CSS
from views import importer, dashboard, prisma

# ── Configuración ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BiblioAnalyzer",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(PREMIUM_CSS, unsafe_allow_html=True)

PAGES = {
    "🚀 Importador de Data":  importer,
    "📑 Metodología PRISMA":  prisma,
    "📊 Dashboard Analítico": dashboard,
}


def _load_db_projects() -> list:
    try:
        return get("projects").get("data", [])
    except APIError:
        return []


# ── Pantalla de bienvenida ────────────────────────────────────────────────────

def _render_welcome() -> None:
    """Pantalla inicial: seleccionar o crear proyecto."""
    st.markdown(
        """
        <div style="text-align:center;padding:2rem 0 1rem;">
            <h1 style="font-size:2.6rem;margin-bottom:0.25rem;">BiblioAnalyzer</h1>
            <p style="color:#64748b;font-size:1.1rem;margin-top:0;">
                Plataforma de Inteligencia Científica Avanzada
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    db_projects = _load_db_projects()
    custom = st.session_state.get("custom_projects", [])
    all_projects = sorted(set(db_projects + custom))

    col_l, col_c, col_r = st.columns([1, 2, 1])

    with col_c:
        # ── Seleccionar proyecto existente ────────────────────────────────────
        if all_projects:
            st.subheader("Seleccionar proyecto existente")
            selected = st.selectbox(
                "Proyectos disponibles",
                all_projects,
                label_visibility="collapsed",
            )
            if st.button("Abrir proyecto", use_container_width=True):
                st.session_state["active_project"] = selected
                st.session_state.setdefault("custom_projects", [])
                st.rerun()

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown(
                "<hr style='border-color:#e2e8f0;margin:0.5rem 0;'>",
                unsafe_allow_html=True,
            )
            st.markdown("<br>", unsafe_allow_html=True)

        # ── Crear nuevo proyecto ──────────────────────────────────────────────
        st.subheader("Crear nuevo proyecto")
        new_name = st.text_input(
            "Nombre del proyecto",
            placeholder="ej: Revisión sistemática IA en salud 2024",
            label_visibility="collapsed",
        )
        if st.button("Crear y abrir proyecto", use_container_width=True):
            name = new_name.strip()
            if not name:
                st.warning("Escribe un nombre para el proyecto.")
            elif name in all_projects:
                st.warning("Ya existe un proyecto con ese nombre.")
            else:
                custom_list = st.session_state.get("custom_projects", [])
                custom_list.append(name)
                st.session_state["custom_projects"] = custom_list
                st.session_state["active_project"] = name
                st.rerun()


# ── App principal ─────────────────────────────────────────────────────────────

def _render_app(project_id: str) -> None:
    """Sidebar + contenido de la página activa."""
    # Sidebar
    st.sidebar.title("BiblioAnalyzer")
    st.sidebar.caption(f"Proyecto activo: **{project_id}**")
    st.sidebar.markdown("---")

    # Cambiar de proyecto desde sidebar
    db_projects = _load_db_projects()
    custom = st.session_state.get("custom_projects", [])
    all_projects = sorted(set(db_projects + custom))

    with st.sidebar.expander("Cambiar proyecto"):
        if all_projects:
            switch_to = st.selectbox("Proyecto", all_projects, label_visibility="collapsed")
            if st.button("Cambiar", use_container_width=True):
                st.session_state["active_project"] = switch_to
                st.rerun()
        st.markdown("---")
        new_name = st.text_input("Nuevo proyecto", placeholder="Nombre...", label_visibility="collapsed")
        if st.button("Crear", use_container_width=True):
            name = new_name.strip()
            if name and name not in all_projects:
                custom.append(name)
                st.session_state["custom_projects"] = custom
                st.session_state["active_project"] = name
                st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Navegación**")
    menu = st.sidebar.radio("", list(PAGES.keys()), label_visibility="collapsed")

    st.sidebar.markdown("---")
    if st.sidebar.button("Cerrar sesión / Cambiar proyecto", use_container_width=True):
        st.session_state["active_project"] = None
        st.rerun()

    st.sidebar.caption("© 2026 BiblioAnalyzer v3.0")

    # Contenido
    PAGES[menu].render(project_id)


# ── Entrada principal ─────────────────────────────────────────────────────────

active = st.session_state.get("active_project")

if not active:
    _render_welcome()
else:
    _render_app(active)
