"""
Página: Metodología PRISMA — BiblioAnalyzer.

Dividida en tres subfunciones privadas para mantener cada bloque
por debajo de 60 líneas y facilitar el mantenimiento.
"""
import re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from api_client import get, post_form, delete, APIError


# ── Utilidades de texto ───────────────────────────────────────────────────────

def _highlight_text(text: str, include_kw: list, exclude_kw: list) -> str:
    """
    Resalta palabras de inclusión (verde) y exclusión (rojo) en el texto.
    La exclusión tiene prioridad si una palabra aparece en ambas listas.
    """
    if not text:
        return text

    # Construir mapa de término → estilo
    styles: dict[str, str] = {}
    for k in include_kw:
        if k:
            styles[k.lower()] = (
                "background:#dcfce7;color:#15803d;border-radius:3px;"
                "padding:0 3px;font-weight:700;"
            )
    for k in exclude_kw:          # exclusión sobrescribe inclusión
        if k:
            styles[k.lower()] = (
                "background:#fee2e2;color:#b91c1c;border-radius:3px;"
                "padding:0 3px;font-weight:700;"
            )

    all_terms = list(styles.keys())
    if not all_terms:
        return text

    pattern = "|".join(re.escape(t) for t in all_terms)

    def replacer(m: re.Match) -> str:
        word = m.group()
        style = styles.get(word.lower(), "")
        return f'<mark style="{style}">{word}</mark>'

    return re.sub(pattern, replacer, text, flags=re.IGNORECASE)


def _translate_to_spanish(text: str) -> str:
    """Traduce texto al español usando deep-translator (Google Translate)."""
    try:
        from deep_translator import GoogleTranslator
        # Google Translate acepta hasta ~5000 chars por llamada
        chunk = text[:4800]
        translated = GoogleTranslator(source="auto", target="es").translate(chunk)
        suffix = "… [texto recortado]" if len(text) > 4800 else ""
        return translated + suffix
    except ImportError:
        return text + "\n\n⚠️ *Instala `deep-translator` para habilitar la traducción.*"
    except Exception as exc:
        return text + f"\n\n⚠️ *Error al traducir: {exc}*"

# ── SVG reutilizados en el diagrama ──────────────────────────────────────────
_SVG_ARROW_DOWN = (
    '<svg width="200" height="24" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg"><path d="M12 5V19M12 19L5 12M12 19L19 12" '
    'stroke="#64748b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)
_SVG_ARROW_LEFT = (
    '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg"><path d="M19 12H5M5 12L12 5M5 12L12 19" '
    'stroke="#64748b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


# ─────────────────────────────────────────────────────────────────────────────

def render(project_id: str) -> None:
    st.header(f"Metodología PRISMA: {project_id}")

    try:
        res = get("prisma", params={"project_id": project_id})
    except APIError as e:
        st.error(f"Error {e.status_code}: {e.detail}")
        return

    summary = res.get("summary", {})
    logs = res.get("data", [])

    if summary.get("identified", 0) == 0:
        st.warning("No hay registros en este proyecto. Ve al Importador primero.")
        return

    # ── Sección: gestión de bases de datos (antes del cribado) ───────────────
    _render_sources_manager(project_id)

    # ── Palabras clave globales de cribado ────────────────────────────────────
    _render_keyword_config(project_id)
    st.markdown("---")

    _render_wizard(project_id, summary)
    st.markdown("---")
    st.subheader("Diagrama de Flujo PRISMA (Metodología Oficial)")
    _render_prisma_diagram(summary)
    st.markdown("---")
    _render_platform_table(logs)


# ─────────────────────────────────────────────────────────────────────────────

def _render_keyword_config(project_id: str) -> None:
    """
    Panel global de palabras clave de cribado.
    Se muestra debajo de la tabla de bases de datos y aplica a todos los artículos
    durante el cribado manual (etapas 4-5).
    """
    st.markdown("---")
    st.subheader("🔑 Palabras Clave de Cribado")
    st.caption(
        "Define las palabras que se resaltarán en el título, keywords y resumen "
        "durante la revisión manual. **Verde** = posible inclusión · **Rojo** = posible exclusión."
    )

    col_inc, col_exc = st.columns(2)

    inc_raw = col_inc.text_area(
        "Palabras clave de INCLUSIÓN (verde)",
        value=st.session_state.get(f"kw_include_{project_id}", ""),
        placeholder="ej: machine learning, deep learning, neural network",
        height=100,
        key=f"kw_include_input_{project_id}",
    )
    exc_raw = col_exc.text_area(
        "Palabras clave de EXCLUSIÓN (rojo)",
        value=st.session_state.get(f"kw_exclude_{project_id}", ""),
        placeholder="ej: animal, review, children, in vitro",
        height=100,
        key=f"kw_exclude_input_{project_id}",
    )

    if st.button("Guardar palabras clave de cribado", key=f"save_kw_{project_id}"):
        st.session_state[f"kw_include_{project_id}"] = inc_raw
        st.session_state[f"kw_exclude_{project_id}"] = exc_raw
        st.success("Palabras clave guardadas. Se aplicarán en el cribado manual.")

    # Mostrar resumen de las listas activas
    inc_list = [t.strip() for t in inc_raw.split(",") if t.strip()]
    exc_list = [t.strip() for t in exc_raw.split(",") if t.strip()]
    if inc_list or exc_list:
        preview_parts = []
        if inc_list:
            pills = "".join(
                f'<span style="display:inline-block;background:#dcfce7;color:#15803d;'
                f'border-radius:999px;padding:1px 10px;margin:2px;font-size:0.78rem;font-weight:600;">'
                f'{k}</span>' for k in inc_list
            )
            preview_parts.append(f"<b>Inclusión:</b> {pills}")
        if exc_list:
            pills = "".join(
                f'<span style="display:inline-block;background:#fee2e2;color:#b91c1c;'
                f'border-radius:999px;padding:1px 10px;margin:2px;font-size:0.78rem;font-weight:600;">'
                f'{k}</span>' for k in exc_list
            )
            preview_parts.append(f"<b>Exclusión:</b> {pills}")
        st.markdown(" &nbsp;&nbsp; ".join(preview_parts), unsafe_allow_html=True)


def _render_wizard(project_id: str, summary: dict) -> None:
    """Asistente de cribado en 5 etapas con expanders."""
    steps = summary.get("steps", {})
    has_raw = steps.get("raw", 0) > 0
    st.subheader("Asistente de Cribado en Etapas")

    # Etapa 1: Filtro de años
    with st.expander("⏱️ ETAPA 1: Filtro de Años (Búsqueda Inicial)", expanded=has_raw):
        st.write("Excluye documentos publicados fuera del rango de años seleccionado.")
        col_y1, col_y2 = st.columns(2)
        min_y = col_y1.number_input("Año mínimo", 1900, 2026, 2000, step=1, key="min_year_filt")
        max_y = col_y2.number_input("Año máximo", 1900, 2030, 2026, step=1, key="max_year_filt")
        if st.button("Aplicar Filtro de Años"):
            with st.spinner("Filtrando..."):
                try:
                    r = post_form("prisma/filter/year", data={
                        "project_id": project_id,
                        "min_year": int(min_y),
                        "max_year": int(max_y),
                    })
                    n = r.get("excluded", 0)
                    if n > 0:
                        st.warning(f"⚠️ {n} documento(s) excluidos por estar fuera del rango {int(min_y)}–{int(max_y)}.")
                    else:
                        st.info("ℹ️ No se realizó ningún cambio. Todos los documentos están dentro del rango de años.")
                    st.rerun()
                except APIError as e:
                    st.error(f"Error {e.status_code}: {e.detail}")

    # Etapa 2: Deduplicación
    with st.expander("🔄 ETAPA 2: Exclusión por Duplicación", expanded=has_raw):
        st.write("Identifica registros repetidos entre bases de datos (Scopus vs WoS vs etc).")
        if st.button("🔍 Ejecutar Desduplicación Cruzada"):
            with st.spinner("Procesando duplicados..."):
                try:
                    r = post_form("prisma/process", data={"project_id": project_id})
                    n = r.get("results", {}).get("removed", 0)
                    if n > 0:
                        st.warning(f"⚠️ {n} documento(s) eliminados por duplicación.")
                    else:
                        st.info("ℹ️ No se encontraron duplicados. Ningún documento fue excluido.")
                    st.rerun()
                except APIError as e:
                    st.error(f"Error {e.status_code}: {e.detail}")

    # Etapa 3: Filtro por palabras clave
    with st.expander("🔍 ETAPA 3: Exclusión por Palabras Clave (Automático)", expanded=has_raw):
        st.write("Filtra registros que contengan ciertos términos en el Título o Resumen.")
        kw_to_ex = st.text_input(
            "Términos a excluir (separados por comas)",
            "Animal, Childhood, Review, Bio",
            key="kw_excl_filt",
        )
        if st.button("Ejecutar Filtro por Palabras Clave"):
            with st.spinner("Escaneando registros..."):
                try:
                    r = post_form("prisma/filter/keywords", data={"project_id": project_id, "keywords": kw_to_ex})
                    n = r.get("excluded", 0)
                    if n > 0:
                        st.warning(f"⚠️ {n} documento(s) excluidos por contener los términos especificados.")
                    else:
                        st.info("ℹ️ No se realizó ningún cambio. Ningún documento contenía los términos indicados.")
                    st.rerun()
                except APIError as e:
                    st.error(f"Error {e.status_code}: {e.detail}")

    # Etapas 4-5: Cribado manual
    with st.expander("📝 ETAPAS 4-5: Cribado Manual de Contenido", expanded=has_raw):
        raw_count = steps.get("raw", 0)
        st.write(f"Tienes **{raw_count}** registros pendientes de revisión manual.")

        # Leer palabras clave globales guardadas en session_state
        inc_raw = st.session_state.get(f"kw_include_{project_id}", "")
        exc_raw = st.session_state.get(f"kw_exclude_{project_id}", "")
        hl_include = [t.strip() for t in inc_raw.split(",") if t.strip()]
        hl_exclude = [t.strip() for t in exc_raw.split(",") if t.strip()]

        translate_abs = st.toggle("Traducir resumen al español", value=False, key=f"translate_{project_id}")

        if raw_count > 0:
            try:
                docs_res = get("prisma/documents", params={"project_id": project_id, "status": "raw", "limit": 1})
                raw_list = docs_res.get("data", [])
                if raw_list:
                    doc = raw_list[0]
                    st.markdown(f"**Título:** {doc['title']}")
                    st.markdown(f"**Año:** {doc['year']} | **Fuente:** {doc['source']}")

                    # ── Palabras clave del documento ──────────────────────
                    raw_kw = doc.get("keywords") or []
                    if isinstance(raw_kw, str):
                        kw_list = [k.strip() for k in raw_kw.split(";") if k.strip()] or \
                                  [k.strip() for k in raw_kw.split(",") if k.strip()]
                    else:
                        kw_list = [str(k).strip() for k in raw_kw if k]

                    if kw_list:
                        kw_pills = []
                        for k in kw_list:
                            kl = k.lower()
                            is_exc = any(t.lower() in kl for t in hl_exclude)
                            is_inc = any(t.lower() in kl for t in hl_include)
                            if is_exc:
                                style = ("display:inline-block;background:#fee2e2;color:#b91c1c;"
                                         "border:1.5px solid #ef4444;border-radius:999px;"
                                         "padding:2px 10px;margin:2px;font-size:0.8rem;font-weight:700;")
                            elif is_inc:
                                style = ("display:inline-block;background:#dcfce7;color:#15803d;"
                                         "border:1.5px solid #16a34a;border-radius:999px;"
                                         "padding:2px 10px;margin:2px;font-size:0.8rem;font-weight:700;")
                            else:
                                style = ("display:inline-block;background:#ede9fe;color:#4338ca;"
                                         "border-radius:999px;padding:2px 10px;margin:2px;"
                                         "font-size:0.8rem;font-weight:500;")
                            kw_pills.append(f'<span style="{style}">{k}</span>')
                        st.markdown(f"**Keywords:** {''.join(kw_pills)}", unsafe_allow_html=True)
                    else:
                        st.caption("Sin palabras clave registradas.")

                    # ── Abstract con traducción y resaltado ───────────────
                    abstract_orig = doc.get("abstract") or ""
                    with st.expander("Ver Resumen (Abstract)", expanded=True):
                        if translate_abs and abstract_orig:
                            with st.spinner("Traduciendo..."):
                                abstract_text = _translate_to_spanish(abstract_orig)
                            st.caption("Traducción automática al español:")
                        else:
                            abstract_text = abstract_orig

                        if abstract_text:
                            if hl_include or hl_exclude:
                                st.markdown(
                                    _highlight_text(abstract_text, hl_include, hl_exclude),
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.write(abstract_text)
                        else:
                            st.write("Sin resumen disponible.")

                    cols = st.columns(4)
                    if cols[0].button("✅ INCLUIR", type="primary", use_container_width=True):
                        post_form("prisma/filter/manual", data={"doc_id": doc["id"], "new_status": "included"})
                        st.rerun()
                    if cols[1].button("❌ Título/Key", use_container_width=True):
                        post_form("prisma/filter/manual", data={"doc_id": doc["id"], "new_status": "excluded_title_key"})
                        st.rerun()
                    if cols[2].button("❌ Abstract", use_container_width=True):
                        post_form("prisma/filter/manual", data={"doc_id": doc["id"], "new_status": "excluded_abstract"})
                        st.rerun()
                    if cols[3].button("❌ Texto Comp.", use_container_width=True):
                        post_form("prisma/filter/manual", data={"doc_id": doc["id"], "new_status": "excluded_fulltext"})
                        st.rerun()
                else:
                    st.success("¡Cribado completado!")
            except APIError as e:
                st.error(f"Error en terminal: {e.detail}")
        else:
            st.success("Todos los registros han sido procesados. Revisa el diagrama final abajo.")


def _render_prisma_diagram(summary: dict) -> None:
    """Diagrama de flujo PRISMA con cálculos secuenciales."""
    sf = summary.get("steps", {})
    n0 = summary.get("identified", 0)
    e1 = sf.get("excluded_year", 0);      n1 = n0 - e1
    e2 = sf.get("excluded_duplicate", 0); n2 = n1 - e2
    e3 = sf.get("excluded_title_key", 0); n3 = n2 - e3
    e4 = sf.get("excluded_abstract", 0);  n4 = n3 - e4
    e5 = sf.get("excluded_fulltext", 0)
    n5 = summary.get("included", 0)

    def _stage(label_exc, count_exc, count_n, svg_left, svg_down):
        return f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    width:95%;background:aliceblue;padding:10px;border-radius:12px;">
            <div style="border:1px solid #ef4444;border-radius:10px;padding:8px;width:200px;
                        text-align:center;background:#fef2f2;font-size:11px;">
                {label_exc}: <b style="color:#b91c1c;">{count_exc}</b>
            </div>
            <div style="margin:0 10px;">{svg_left}</div>
            <div style="border:2px solid #1e293b;padding:10px;border-radius:10px;
                        text-align:center;width:240px;background:#ffffff;font-size:12px;">
                {count_n}
            </div>
        </div>
        <div style="margin:5px;">{svg_down}</div>"""

    html = f"""
    <div style="font-family:'Segoe UI',sans-serif;display:flex;flex-direction:column;
                align-items:center;background:#ffffff;padding:30px;border-radius:12px;
                color:#1e293b;border:1px solid #e2e8f0;width:100%;max-width:850px;margin:auto;">

        <!-- IDENTIFICACIÓN -->
        <div style="display:flex;width:100%;justify-content:center;align-items:center;">
            <div style="border:1px solid #1e293b;padding:10px;border-radius:8px;font-weight:700;
                        writing-mode:vertical-rl;transform:rotate(180deg);height:120px;width:40px;
                        display:flex;align-items:center;justify-content:center;background:#f1f5f9;
                        font-size:11px;letter-spacing:1px;color:#475569;text-align:center;">IDENTIFICACIÓN</div>
            <div style="flex-grow:1;max-width:550px;display:flex;flex-direction:column;align-items:center;">
                <div style="border:2px solid #1e293b;padding:15px 10px;border-radius:12px;
                            text-align:center;width:320px;background:#ffffff;
                            box-shadow:0 4px 6px -1px rgb(0 0 0/0.1);">
                    <span style="font-size:14px;font-weight:700;">Bases de Datos</span><br>
                    <span style="font-size:12px;color:#64748b;">Total (n₀) = <b>{n0}</b></span>
                </div>
                <div style="margin:10px;">{_SVG_ARROW_DOWN}</div>
            </div>
        </div>

        <!-- CRIBADO -->
        <div style="display:flex;width:100%;justify-content:center;align-items:center;margin-top:5px;">
            <div style="border:1px solid #1e293b;padding:10px;border-radius:8px;font-weight:700;
                        writing-mode:vertical-rl;transform:rotate(180deg);height:500px;width:40px;
                        display:flex;align-items:center;justify-content:center;background:#f1f5f9;
                        font-size:11px;letter-spacing:1px;color:#475569;text-align:center;">CRIBADO</div>
            <div style="flex-grow:1;max-width:550px;display:flex;flex-direction:column;align-items:center;">
                {_stage("Exclusión por año",      e1, f"n₁ = <b>{n1}</b>", _SVG_ARROW_LEFT, _SVG_ARROW_DOWN)}
                {_stage("Exclusión duplicados",   e2, f"n₂ = <b>{n2}</b>", _SVG_ARROW_LEFT, _SVG_ARROW_DOWN)}
                {_stage("Exclusión título/key",   e3, f"n₃ = <b>{n3}</b>", _SVG_ARROW_LEFT, _SVG_ARROW_DOWN)}
                {_stage("Exclusión resumen",      e4, f"n₄ = <b>{n4}</b>", _SVG_ARROW_LEFT, _SVG_ARROW_DOWN)}
                {_stage("Exclusión texto comp.",  e5, f"n₅ = <b>{n5}</b>", _SVG_ARROW_LEFT, _SVG_ARROW_DOWN)}
            </div>
        </div>

        <!-- INCLUSIÓN -->
        <div style="display:flex;width:100%;justify-content:center;align-items:center;margin-top:5px;">
            <div style="border:1px solid #1e293b;padding:10px;border-radius:8px;font-weight:700;
                        writing-mode:vertical-rl;transform:rotate(180deg);height:120px;width:40px;
                        display:flex;align-items:center;justify-content:center;background:#f1f5f9;
                        font-size:11px;letter-spacing:1px;color:#475569;text-align:center;">INCLUSIÓN</div>
            <div style="flex-grow:1;max-width:550px;display:flex;flex-direction:column;align-items:center;">
                <div style="border:2px solid #059669;padding:18px 10px;border-radius:12px;
                            text-align:center;width:340px;background:#f0fdf4;
                            box-shadow:0 10px 15px -3px rgb(0 0 0/0.1);">
                    <span style="font-size:15px;color:#065f46;font-weight:800;">Artículos Incluidos</span><br>
                    <span style="font-size:13px;color:#059669;">Final (n_final) = <b>{n5}</b></span>
                </div>
            </div>
        </div>
    </div>
    """
    components.html(html, height=860, scrolling=False)


def _render_platform_table(logs: list) -> None:
    """Tabla de registros agrupados por plataforma."""
    if not logs:
        return
    st.subheader("Registros por Plataforma")
    df_logs = pd.DataFrame(logs)
    plat_summary = (
        df_logs.groupby("platform")
        .agg(Registros=("records_identified", "sum"), Archivos=("filename", "count"))
    )
    st.table(plat_summary)


def _render_sources_manager(project_id: str) -> None:
    """
    Sección de gestión de bases de datos importadas.
    Permite ver, seleccionar y eliminar bases antes del cribado.
    """
    st.subheader("🗄️ Gestión de Bases de Datos Importadas")

    try:
        res = get("import/sources", params={"project_id": project_id})
        sources = res.get("data", [])
    except APIError as e:
        st.error(f"Error al cargar fuentes: {e.detail}")
        return

    if not sources:
        st.info("No hay bases de datos importadas.")
        return

    # ── Tabla de estado por fuente ────────────────────────────────────────────
    rows = []
    for s in sources:
        src = s.get("source", "Desconocido")
        rows.append({
            "Base de Datos":  src,
            "Total":          s.get("total", 0),
            "Raw":            s.get("raw", 0),
            "Incluidos":      s.get("included", 0),
            "Excl. Fuente":   s.get("excluded_source", 0),
            "Otros excluidos": sum(
                s.get(k, 0) for k in
                ["excluded_year", "excluded_duplicate", "excluded_title_key",
                 "excluded_abstract", "excluded_fulltext"]
            ),
        })

    df_sources = pd.DataFrame(rows)
    st.dataframe(df_sources, use_container_width=True, hide_index=True)

    # ── Selección de bases para el cribado ────────────────────────────────────
    all_source_names = [s.get("source", "") for s in sources]

    # Una fuente está "desactivada" si todos sus docs están en excluded_source
    active_source_names = [
        s.get("source", "") for s in sources
        if s.get("excluded_source", 0) < s.get("total", 1)
    ]

    with st.expander("✅ Seleccionar bases para incluir en el cribado", expanded=True):
        st.caption("Las bases NO seleccionadas pasarán a estado `excluded_source`.")
        selected = st.multiselect(
            "Bases activas",
            options=all_source_names,
            default=active_source_names,
            key=f"sources_select_{project_id}",
        )
        if st.button("Aplicar selección", key=f"apply_sources_{project_id}"):
            if not selected:
                st.warning("Debes seleccionar al menos una base.")
            else:
                try:
                    r = post_form(
                        "prisma/select-sources",
                        data={"project_id": project_id, "selected_sources": ",".join(selected)},
                    )
                    st.success(
                        f"Selección aplicada. "
                        f"Excluidos: {r.get('excluded', 0)} | "
                        f"Restaurados: {r.get('restored', 0)}"
                    )
                    st.rerun()
                except APIError as e:
                    st.error(f"Error: {e.detail}")

    # ── Eliminar base de datos ─────────────────────────────────────────────────
    with st.expander("🗑️ Eliminar base de datos permanentemente"):
        st.warning("Esta acción elimina **todos los documentos** de la base seleccionada. No se puede deshacer.")
        source_to_delete = st.selectbox(
            "Base a eliminar",
            options=all_source_names,
            key=f"source_delete_{project_id}",
        )
        confirm = st.checkbox("Confirmo que quiero eliminar esta base", key=f"confirm_delete_{project_id}")
        if st.button("Eliminar base", type="primary", key=f"btn_delete_{project_id}"):
            if not confirm:
                st.error("Debes confirmar la eliminación primero.")
            else:
                try:
                    r = delete(
                        "import/source",
                        params={"project_id": project_id, "source": source_to_delete},
                    )
                    st.success(f"Base '{source_to_delete}' eliminada. {r.get('deleted', 0)} documentos borrados.")
                    st.rerun()
                except APIError as e:
                    st.error(f"Error {e.status_code}: {e.detail}")
