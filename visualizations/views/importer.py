"""
Página: Importador de Data — BiblioAnalyzer.
"""
import streamlit as st
from api_client import post_form, get, APIError


def render(project_id: str) -> None:
    st.header(f"Integración de Corpus: {project_id}")

    tab_upload, tab_reuse = st.tabs([
        "📁 Subir nuevo archivo",
        "♻️ Usar base existente de otro proyecto",
    ])

    with tab_upload:
        _render_upload(project_id)

    with tab_reuse:
        _render_reuse(project_id)

    # ── Estado actual del proyecto ────────────────────────────────────────────
    st.markdown("---")
    _render_project_status(project_id)


# ── Subir archivo ─────────────────────────────────────────────────────────────

def _render_upload(project_id: str) -> None:
    st.info("💡 Sube tus archivos para consolidación, desambiguación y deduplicación automática.")

    col_type = st.selectbox(
        "Plataforma de Origen",
        ["Scopus", "WoS", "SciELO", "Redalyc", "CSV", "BibTeX"],
        key="upload_platform",
    )
    uploaded_file = st.file_uploader(
        "Arrastra tu documento bibliográfico",
        type=["csv", "ris", "bib"],
        key="upload_file",
    )

    if st.button("Procesar e Integrar", key="btn_upload"):
        if not uploaded_file:
            st.warning("Adjunta un documento primero.")
            return

        with st.spinner("Normalizando y ejecutando deduplicación cruzada..."):
            try:
                files = {
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type or "application/octet-stream",
                    )
                }
                res = post_form("import", data={"source": col_type, "project_id": project_id}, files=files)

                st.balloons()
                st.success(f"¡Éxito! Archivo integrado al proyecto '{project_id}'.")

                prisma = res.get("prisma", {})
                if prisma:
                    st.markdown("#### Resultado de esta carga")
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Identificados",        prisma.get("records_identified", 0))
                    c2.metric("Duplicados encontrados", prisma.get("duplicates_found", 0))
                    c3.metric("Registros guardados",   prisma.get("records_imported", 0))

                    raw_count = prisma.get("records_imported", 0)
                    if raw_count > 0:
                        st.warning(
                            f"📋 **{raw_count} registros en estado `raw`** (pendientes de cribado). "
                            "Ve a **📑 Metodología PRISMA** para procesarlos antes de analizar."
                        )
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")


# ── Reutilizar base de otro proyecto ─────────────────────────────────────────

def _render_reuse(project_id: str) -> None:
    st.info(
        "♻️ Selecciona una base ya importada en otro proyecto. "
        "Se creará una **copia independiente** en el proyecto actual con estado `raw`, "
        "lista para un cribado propio sin afectar el proyecto de origen."
    )

    try:
        res = get("import/all-sources")
        all_sources = res.get("data", [])
    except APIError as e:
        st.error(f"No se pudo cargar la lista de fuentes: {e.detail}")
        return

    # Filtrar fuentes de OTROS proyectos
    other_sources = [s for s in all_sources if s.get("project_id") != project_id]

    if not other_sources:
        st.info("No hay bases importadas en otros proyectos todavía.")
        return

    # Construir opciones legibles
    options = {
        f"{s['source']}  ·  proyecto: {s['project_id']}  ·  {s['total']} docs": s
        for s in other_sources
    }

    selected_label = st.selectbox(
        "Base disponible",
        list(options.keys()),
        key="reuse_source_select",
    )
    selected = options[selected_label]

    st.markdown(
        f"**Proyecto origen:** `{selected['project_id']}`  "
        f"&nbsp;·&nbsp; **Base:** `{selected['source']}`  "
        f"&nbsp;·&nbsp; **Documentos:** {selected['total']}",
        unsafe_allow_html=True,
    )

    if st.button("Copiar al proyecto actual", key="btn_copy_source", use_container_width=True):
        with st.spinner(f"Copiando {selected['total']} documentos..."):
            try:
                r = post_form("import/copy-source", data={
                    "from_project": selected["project_id"],
                    "source":       selected["source"],
                    "to_project":   project_id,
                })
                copied = r.get("copied", 0)
                st.success(
                    f"✅ {copied} documentos copiados al proyecto **{project_id}** "
                    f"con estado `raw`. Puedes iniciar el cribado PRISMA."
                )
                st.rerun()
            except APIError as e:
                st.error(f"Error {e.status_code}: {e.detail}")


# ── Estado del proyecto ───────────────────────────────────────────────────────

def _render_project_status(project_id: str) -> None:
    st.subheader(f"Estado del proyecto: {project_id}")
    try:
        res = get("prisma", params={"project_id": project_id})
        summary = res.get("summary", {})
        steps   = summary.get("steps", {})
        identified = summary.get("identified", 0)
        included   = summary.get("included", 0)
        raw        = steps.get("raw", 0)

        if identified == 0:
            st.info("No hay documentos importados aún. Sube un archivo para comenzar.")
            return

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total importados", identified)
        col2.metric(
            "Pendientes (raw)", raw,
            delta=f"-{raw} por cribar" if raw > 0 else None,
            delta_color="inverse",
        )
        col3.metric("Incluidos", included)
        col4.metric("Excluidos", identified - included - raw)

        if raw > 0:
            st.warning(f"⚠️ Hay **{raw} documentos pendientes** de cribado PRISMA.")

        # ── Bases importadas en este proyecto ─────────────────────────────────
        try:
            src_res = get("import/sources", params={"project_id": project_id})
            sources = src_res.get("data", [])
            if sources:
                import pandas as pd
                st.markdown("**Bases de datos en este proyecto:**")
                df = pd.DataFrame([
                    {
                        "Base":     s.get("source", "—"),
                        "Total":    s.get("total", 0),
                        "Raw":      s.get("raw", 0),
                        "Incluidos": s.get("included", 0),
                        "Excluidos": sum(
                            s.get(k, 0) for k in
                            ["excluded_year", "excluded_duplicate",
                             "excluded_title_key", "excluded_abstract",
                             "excluded_fulltext", "excluded_source"]
                        ),
                    }
                    for s in sources
                ])
                st.dataframe(df, use_container_width=True, hide_index=True)
        except APIError:
            pass

    except APIError:
        pass
