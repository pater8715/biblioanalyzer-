"""
BiblioAnalyzer API - Arquitectura Hexagonal

Enrutador HTTP puro: recibe requests, delega a casos de uso, retorna responses.
No contiene lógica de negocio.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import pandas as pd

from infrastructure.config.dependency_injection import (
    get_document_repository,
    get_prisma_log_repository,
    get_file_reader_adapter,
)
from infrastructure.adapters.sjr_adapter import get_sjr_adapter
from application.use_cases.import_documents import ImportDocumentsUseCase
from application.use_cases.analyze_corpus import AnalyzeCorpusUseCase
from application.use_cases.process_prisma import ProcessPrismaUseCase
from domain.services.bibliometric_service import BibliometricCalculator
from domain.services.network_service import NetworkBuilder
from domain.services.normalizer_service import TextNormalizer
from domain.services.nlp_classifier_service import NLPClassifierService


@asynccontextmanager
async def lifespan(app: FastAPI):
    from infrastructure.config.database import init_db
    init_db()
    yield


app = FastAPI(
    title="BiblioAnalyzer API",
    version="3.0.0",
    description="API para análisis bibliométrico con arquitectura hexagonal",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Health ──────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def health_check():
    return {"status": "operational", "service": "BiblioAnalyzer", "version": "3.0.0"}


# ─── Projects ────────────────────────────────────────────────────────────────

@app.get("/projects", tags=["Projects"])
async def list_projects():
    try:
        repo = get_document_repository()
        projects = await repo.get_projects()
        return {"status": "success", "data": projects}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Import ──────────────────────────────────────────────────────────────────

@app.post("/import", tags=["Import"])
async def import_documents(
    file: UploadFile = File(...),
    source: str = Form(default="CSV"),
    project_id: str = Form(default="default"),
):
    if not file:
        raise HTTPException(status_code=400, detail="Se requiere un archivo")

    try:
        content = await file.read()
        filename = getattr(file, "filename", "").lower()
        reader = get_file_reader_adapter()

        if source == "Scopus" or filename.endswith(".csv"):
            df = reader.read_csv(content)
        elif source == "WoS" or filename.endswith(".ris"):
            df = reader.read_ris(content)
        elif source == "BibTeX" or filename.endswith(".bib"):
            df = reader.read_bibtex(content)
        else:
            if filename.endswith(".csv"):
                df = reader.read_csv(content)
            elif filename.endswith(".ris"):
                df = reader.read_ris(content)
            elif filename.endswith(".bib"):
                df = reader.read_bibtex(content)
            else:
                raise HTTPException(status_code=400, detail="Tipo de archivo no soportado")

        if df.empty:
            return {"status": "success", "message": "Archivo vacío", "count": 0}

        df = TextNormalizer.normalize_dataframe(df)

        use_case = ImportDocumentsUseCase(
            document_repository=get_document_repository(),
            prisma_log_repository=get_prisma_log_repository(),
        )
        result = await use_case.execute(
            df=df,
            project_id=project_id,
            source=source,
            filename=file.filename or "unknown",
        )

        return {
            "status": "success" if result.success else "error",
            "project_id": project_id,
            "prisma": {
                "records_identified": result.records_identified,
                "records_imported": result.records_imported,
                "duplicates_found": result.duplicates_found,
                "message": "Carga inicial completada. Ejecute el cribado en la sección PRISMA.",
            },
            "errors": result.errors,
            "warnings": result.warnings,
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ─── Sources (gestión de bases de datos importadas) ──────────────────────────

@app.get("/import/sources", tags=["Import"])
async def list_sources(project_id: str = Query(default="default")):
    """Lista las bases de datos importadas con conteo de documentos por estado."""
    try:
        repo = get_document_repository()
        summary = await repo.get_sources_summary(project_id)
        return {"status": "success", "data": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/import/all-sources", tags=["Import"])
async def list_all_sources():
    """Lista todas las fuentes importadas en TODOS los proyectos (para reutilización)."""
    try:
        repo = get_document_repository()
        summary = await repo.get_all_sources_summary()
        return {"status": "success", "data": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/import/copy-source", tags=["Import"])
async def copy_source(
    from_project: str = Form(...),
    source: str = Form(...),
    to_project: str = Form(...),
):
    """Copia todos los docs de una fuente de un proyecto a otro (nuevos IDs, status=raw)."""
    try:
        if from_project == to_project:
            raise HTTPException(status_code=400, detail="El proyecto origen y destino son iguales.")
        repo = get_document_repository()
        copied = await repo.copy_source_to_project(
            from_project=from_project, source=source, to_project=to_project
        )
        return {"status": "success", "copied": copied}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/import/source", tags=["Import"])
async def delete_source(
    project_id: str = Query(...),
    source: str = Query(...),
):
    """Elimina permanentemente todos los documentos de una base de datos del proyecto."""
    try:
        repo = get_document_repository()
        deleted = await repo.delete_by_source(project_id=project_id, source=source)
        return {"status": "success", "deleted": deleted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prisma/select-sources", tags=["PRISMA"])
async def select_sources(
    project_id: str = Form(...),
    selected_sources: str = Form(...),
):
    """
    Activa/desactiva bases de datos para el cribado.
    - Documentos de fuentes NO seleccionadas pasan a excluded_source.
    - Documentos de fuentes seleccionadas que estaban excluded_source vuelven a raw.
    """
    try:
        repo = get_document_repository()
        selected = [s.strip() for s in selected_sources.split(",") if s.strip()]

        # Obtener todas las fuentes del proyecto
        summary = await repo.get_sources_summary(project_id)
        all_sources = [s["source"] for s in summary]

        to_exclude = [s for s in all_sources if s not in selected]
        to_restore = [s for s in selected if s in all_sources]

        excluded = await repo.exclude_by_source(project_id, to_exclude) if to_exclude else 0

        restored = 0
        for src in to_restore:
            restored += await repo.restore_source(project_id, src)

        return {
            "status": "success",
            "excluded": excluded,
            "restored": restored,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── PRISMA ──────────────────────────────────────────────────────────────────

@app.post("/prisma/filter/keywords", tags=["PRISMA"])
async def filter_by_keywords(project_id: str = Form(...), keywords: str = Form(...)):
    """Excluye documentos que contengan las palabras clave en título, resumen o keywords."""
    try:
        kw_list = [k.strip().lower() for k in keywords.split(",") if k.strip()]
        if not kw_list:
            return {"status": "success", "excluded": 0}

        use_case = ProcessPrismaUseCase(document_repository=get_document_repository())
        result = await use_case.filter_by_keywords(project_id=project_id, keywords=kw_list)

        if not result.success:
            raise HTTPException(status_code=500, detail=result.errors)

        return {"status": "success", "excluded": result.excluded_by_keywords}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prisma/process", tags=["PRISMA"])
async def process_prisma_screening(project_id: str = Form(...)):
    """Ejecuta la deduplicación sobre documentos 'raw' del proyecto."""
    try:
        use_case = ProcessPrismaUseCase(document_repository=get_document_repository())
        result = await use_case.process_duplicates(project_id=project_id)

        if not result.success:
            raise HTTPException(status_code=500, detail=result.errors)

        return {
            "status": "success",
            "results": {
                "processed": result.processed,
                "removed": result.duplicates_removed,
                "remaining_raw": result.remaining_raw,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prisma/filter/year", tags=["PRISMA"])
async def filter_by_year(
    project_id: str = Form(...),
    min_year: int = Form(default=2000),
    max_year: int = Form(default=2026),
):
    """Excluye documentos fuera del rango de años especificado."""
    try:
        use_case = ProcessPrismaUseCase(document_repository=get_document_repository())
        result = await use_case.filter_by_year(
            project_id=project_id, min_year=min_year, max_year=max_year
        )

        if not result.success:
            raise HTTPException(status_code=500, detail=result.errors)

        return {"status": "success", "excluded": result.excluded_by_year}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prisma/filter/manual", tags=["PRISMA"])
async def manual_screening(doc_id: str = Form(...), new_status: str = Form(...)):
    """Actualiza el estado de un documento de forma manual."""
    try:
        repo = get_document_repository()
        doc = await repo.find_by_id(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Documento no encontrado")

        await repo.update_status(document_id=doc_id, new_status=new_status)
        return {"status": "success"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/prisma/documents", tags=["PRISMA"])
async def list_prisma_documents(
    project_id: str = Query(default="default"),
    status: str = Query(default="raw"),
    limit: int = 100,
):
    """Lista documentos filtrados por estado para cribado manual."""
    try:
        repo = get_document_repository()
        documents = await repo.find_by_project(project_id, status, limit)
        return {"status": "success", "data": [doc.to_dict() for doc in documents]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/prisma", tags=["PRISMA"])
async def get_prisma_summary(project_id: str = Query(default="default")):
    """Resumen del flujo PRISMA."""
    try:
        use_case = ProcessPrismaUseCase(document_repository=get_document_repository())
        summary = await use_case.get_prisma_summary(project_id=project_id)

        logs_entities = await get_prisma_log_repository().find_by_project(project_id)
        logs = [e.to_dict() for e in logs_entities] if logs_entities else []

        return {"status": "success", "data": logs, "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Analysis ────────────────────────────────────────────────────────────────

def _docs_to_df(documents) -> pd.DataFrame:
    """Convierte lista de entidades Document a DataFrame."""
    return pd.DataFrame([doc.to_dict() for doc in documents])


@app.get("/analysis", tags=["Analysis"])
async def analyze_documents(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    status: str = Query(default="included"),
):
    """
    Análisis bibliométrico completo del corpus.
    - status='included' → solo documentos aprobados (post-PRISMA)
    - status='raw'      → documentos sin cribar
    - status='all'      → todos los documentos del proyecto
    """
    try:
        repo = get_document_repository()
        if status == "all":
            documents = await repo.find_by_project_any_status(project_id, limit)
        else:
            documents = await repo.find_by_project(project_id, status, limit)

        if not documents:
            return {"status": "success", "data": {}}

        df = _docs_to_df(documents)

        G = NetworkBuilder.create_coauthorship_network(df)
        net_stats = NetworkBuilder.get_network_stats(G)

        return {
            "status": "success",
            "data": {
                "total_documents": len(documents),
                "yearly_distribution":    BibliometricCalculator.calculate_yearly_distribution(df),
                "impact_indicators":      BibliometricCalculator.calculate_citation_impact(df),
                "top_authors":            BibliometricCalculator.calculate_top_authors(df),
                "top_journals":           BibliometricCalculator.calculate_top_journals(df),
                "citation_distribution":  BibliometricCalculator.calculate_citation_distribution(df),
                "yearly_citations":       BibliometricCalculator.calculate_yearly_citation_distribution(df),
                "collaboration_index":    BibliometricCalculator.calculate_collaboration_index(df),
                "bradford_zones":         BibliometricCalculator.calculate_bradford_zones(df),
                "journal_quartiles":      BibliometricCalculator.calculate_journal_quartiles(df, get_sjr_adapter()),
                "recommendations":        BibliometricCalculator.generate_recommendations(df, net_stats.get("density", 0.0)),
                "network_stats":          net_stats,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analysis/authors", tags=["Analysis"])
async def analyze_authors(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    top_n: int = 20,
    status: str = Query(default="included"),
):
    """H-index y citas por autor."""
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}}

        df = _docs_to_df(documents)

        return {
            "status": "success",
            "data": {
                "author_indices":       BibliometricCalculator.calculate_author_h_index(df, top_n=top_n),
                "citations_per_author": BibliometricCalculator.calculate_citations_per_author(df, top_n=top_n),
                "lotka_distribution":   BibliometricCalculator.calculate_lotka_distribution(df),
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analysis/journals", tags=["Analysis"])
async def analyze_journals(
    project_id: str = Query(default="default"),
    status: str = Query(default="included"),
    limit: int = 5000,
):
    """Distribución de revistas por cuartil SJR (Q1/Q2/Q3/Q4)."""
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )
        if not documents:
            return {"status": "success", "data": {}}

        df = _docs_to_df(documents)
        return {
            "status": "success",
            "data": BibliometricCalculator.calculate_journal_quartiles(df, get_sjr_adapter()),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analysis/countries", tags=["Analysis"])
async def analyze_countries(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    status: str = Query(default="included"),
):
    """Distribución de producción científica por país."""
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}}

        df = _docs_to_df(documents)
        return {
            "status": "success",
            "data": BibliometricCalculator.calculate_country_distribution(df),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Networks ────────────────────────────────────────────────────────────────

@app.get("/network", tags=["Networks"])
async def get_coauthorship_network(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    min_edges: int = 1,
    status: str = Query(default="included"),
):
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}, "stats": {}}

        df = _docs_to_df(documents)
        G = NetworkBuilder.create_coauthorship_network(df, min_edges=min_edges)

        return {
            "status": "success",
            "data": NetworkBuilder.network_to_dict(G),
            "stats": NetworkBuilder.get_network_stats(G),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/keywords", tags=["Networks"])
async def get_keyword_network(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    min_edges: int = 2,
    status: str = Query(default="included"),
    keyword_type: str = Query(default="all"),
):
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}, "stats": {}}

        df = _docs_to_df(documents)
        G = NetworkBuilder.create_keyword_network(df, min_edges=min_edges, keyword_type=keyword_type)

        return {
            "status": "success",
            "data": NetworkBuilder.network_to_dict(G),
            "stats": NetworkBuilder.get_network_stats(G),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/thematic-map", tags=["Networks"])
async def get_thematic_map(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    min_edges: int = 2,
    status: str = Query(default="included"),
    keyword_type: str = Query(default="all"),
):
    """
    Mapa Temático de Cobo et al. (2011): clasifica clusters de keywords
    en 4 cuadrantes por centralidad (relevancia externa) y densidad (cohesión interna).
    """
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": []}

        df = _docs_to_df(documents)
        G = NetworkBuilder.create_keyword_network(df, min_edges=min_edges, keyword_type=keyword_type)
        clusters = NetworkBuilder.calculate_thematic_map(G)

        return {"status": "success", "data": clusters}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/copapers", tags=["Networks"])
async def get_copapers_network(
    project_id: str = Query(default="default"),
    limit: int = 2000,
    min_shared: int = 2,
    status: str = Query(default="included"),
):
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}, "stats": {}}

        df = _docs_to_df(documents)
        G = NetworkBuilder.create_copapers_network(df, min_shared_authors=min_shared)

        return {
            "status": "success",
            "data": NetworkBuilder.network_to_dict(G),
            "stats": NetworkBuilder.get_network_stats(G),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/bibliographic-coupling", tags=["Networks"])
async def get_bibliographic_coupling(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    min_shared: int = 1,
    status: str = Query(default="included"),
):
    """
    Red de Bibliographic Coupling (Kessler, 1963): dos documentos se conectan
    si comparten referencias bibliográficas. Peso = Jaccard similarity.
    Requiere que los documentos del corpus tengan el campo 'references'.
    """
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}, "stats": {}, "has_references": False}

        df = _docs_to_df(documents)
        has_refs = "references" in df.columns and df["references"].apply(
            lambda x: isinstance(x, list) and len(x) > 0
        ).any()

        if not has_refs:
            return {
                "status": "success",
                "data": {},
                "stats": {},
                "has_references": False,
                "message": "El corpus no contiene referencias bibliográficas. Importa archivos Scopus CSV o WoS RIS con el campo 'References' / 'Cited References'.",
            }

        G = NetworkBuilder.create_bibliographic_coupling_network(df, min_shared=min_shared)
        return {
            "status": "success",
            "data": NetworkBuilder.network_to_dict(G),
            "stats": NetworkBuilder.get_network_stats(G),
            "has_references": True,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/cocitation", tags=["Networks"])
async def get_cocitation_network(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    min_cocitations: int = 2,
    status: str = Query(default="included"),
):
    """
    Red de Co-citación (Small, 1973): dos referencias son co-citadas si aparecen
    juntas en la lista de referencias de al menos N documentos del corpus.
    """
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}, "stats": {}, "has_references": False}

        df = _docs_to_df(documents)
        has_refs = "references" in df.columns and df["references"].apply(
            lambda x: isinstance(x, list) and len(x) > 0
        ).any()

        if not has_refs:
            return {
                "status": "success",
                "data": {},
                "stats": {},
                "has_references": False,
                "message": "El corpus no contiene referencias bibliográficas. Importa archivos Scopus CSV o WoS RIS con el campo 'References' / 'Cited References'.",
            }

        G = NetworkBuilder.create_cocitation_network(df, min_cocitations=min_cocitations)
        return {
            "status": "success",
            "data": NetworkBuilder.network_to_dict(G),
            "stats": NetworkBuilder.get_network_stats(G),
            "has_references": True,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Export ──────────────────────────────────────────────────────────────────

@app.get("/export/documents", tags=["Export"])
async def export_documents(
    project_id: str = Query(default="default"),
    status: str = Query(default="included"),
    limit: int = 10000,
):
    """Exporta la lista de documentos del corpus como CSV."""
    from fastapi.responses import StreamingResponse
    import io

    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )
        if not documents:
            return {"status": "success", "data": []}

        df = _docs_to_df(documents)
        export_cols = [c for c in ["title", "authors", "year", "journal", "citations", "doi", "status", "source"] if c in df.columns]
        df_export = df[export_cols].copy()
        if "authors" in df_export.columns:
            df_export["authors"] = df_export["authors"].apply(
                lambda x: "; ".join(x) if isinstance(x, list) else str(x)
            )

        buf = io.StringIO()
        df_export.to_csv(buf, index=False, encoding="utf-8-sig")
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=documents_{project_id}_{status}.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/authors", tags=["Export"])
async def export_authors(
    project_id: str = Query(default="default"),
    status: str = Query(default="included"),
    limit: int = 10000,
):
    """Exporta métricas por autor (H-Index, G-Index, i10, citas) como CSV."""
    from fastapi.responses import StreamingResponse
    import io

    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )
        if not documents:
            return {"status": "success", "data": []}

        df = _docs_to_df(documents)
        author_idx = BibliometricCalculator.calculate_author_h_index(df, top_n=10000)
        cites_per_author = BibliometricCalculator.calculate_citations_per_author(df, top_n=10000)

        rows = []
        for author, metrics in author_idx.items():
            rows.append({
                "Autor":         author,
                "H-Index":       metrics["h_index"],
                "G-Index":       metrics["g_index"],
                "i10-Index":     metrics.get("i10_index", 0),
                "Papers":        metrics["total_papers"],
                "Citas Totales": metrics["total_citations"],
            })

        buf = io.StringIO()
        pd.DataFrame(rows).to_csv(buf, index=False, encoding="utf-8-sig")
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=authors_{project_id}_{status}.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/prisma-summary", tags=["Export"])
async def export_prisma_summary(project_id: str = Query(default="default")):
    """Exporta el resumen del flujo PRISMA como CSV."""
    from fastapi.responses import StreamingResponse
    import io

    try:
        use_case = ProcessPrismaUseCase(document_repository=get_document_repository())
        summary = await use_case.get_prisma_summary(project_id=project_id)

        steps = summary.get("steps", {})
        rows = [{"Etapa": k, "Documentos": v} for k, v in steps.items()]
        rows.append({"Etapa": "included", "Documentos": summary.get("included", 0)})

        buf = io.StringIO()
        pd.DataFrame(rows).to_csv(buf, index=False, encoding="utf-8-sig")
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=prisma_{project_id}.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── NLP ─────────────────────────────────────────────────────────────────────

@app.get("/nlp/clusters", tags=["NLP"])
async def get_clusters(
    project_id: str = Query(default="default"),
    limit: int = 5000,
    clusters: int = 5,
    status: str = Query(default="included"),
    method: str = Query(default="kmeans"),
):
    """
    Clustering temático del corpus.
    - method='kmeans' → K-Means sobre TF-IDF (default)
    - method='lda'    → Latent Dirichlet Allocation
    """
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {}}

        df = _docs_to_df(documents)
        results = NLPClassifierService.classify_topics(df, num_clusters=clusters, method=method)

        return {"status": "success", "data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/nlp/optimal-k", tags=["NLP"])
async def get_optimal_k(
    project_id: str = Query(default="default"),
    max_k: int = 10,
    status: str = Query(default="included"),
    limit: int = 2000,
):
    """Calcula silhouette score para k=2..max_k y sugiere el k óptimo."""
    try:
        repo = get_document_repository()
        documents = (
            await repo.find_by_project_any_status(project_id, limit)
            if status == "all"
            else await repo.find_by_project(project_id, status, limit)
        )

        if not documents:
            return {"status": "success", "data": {"scores": {}, "optimal_k": 5}}

        df = _docs_to_df(documents)
        result = NLPClassifierService.find_optimal_clusters(df, max_k=max_k)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
