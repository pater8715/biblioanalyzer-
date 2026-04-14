"""
Integration Tests — Flujo completo Import → PRISMA → Analysis

Usa SQLite en memoria para probar la integración real entre:
  - SqlAlchemyDocumentRepository
  - SqlAlchemyPrismaLogRepository
  - ImportDocumentsUseCase
  - ProcessPrismaUseCase
"""
import pytest
import pytest_asyncio
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from infrastructure.adapters.persistence.models.document_db import Base as DocBase, DocumentDB
from infrastructure.adapters.persistence.models.prisma_log_db import Base as LogBase
from infrastructure.adapters.persistence.sqlalchemy_document_repository import SqlAlchemyDocumentRepository
from infrastructure.adapters.persistence.sqlalchemy_prisma_log_repository import SqlAlchemyPrismaLogRepository
from application.use_cases.import_documents import ImportDocumentsUseCase
from application.use_cases.process_prisma import ProcessPrismaUseCase
from domain.entities.document import Document


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def db_session():
    """Sesión SQLite en memoria, tablas creadas y destruidas por test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    DocBase.metadata.create_all(engine)
    LogBase.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    DocBase.metadata.drop_all(engine)
    LogBase.metadata.drop_all(engine)


@pytest.fixture
def doc_repo(db_session):
    return SqlAlchemyDocumentRepository(db_session)


@pytest.fixture
def log_repo(db_session):
    return SqlAlchemyPrismaLogRepository(db_session)


@pytest.fixture
def sample_df():
    return pd.DataFrame([
        {
            "title": "Machine Learning in Healthcare",
            "abstract": "A study on ML applications in medicine.",
            "authors": ["Smith, J.", "Doe, A."],
            "year": 2021,
            "journal": "Journal A",
            "doi": "10.1/ml-health",
            "citations": 15,
            "keywords": ["ML", "Healthcare"],
            "source": "scopus",
        },
        {
            "title": "Deep Learning Review",
            "abstract": "Comprehensive review of DL architectures.",
            "authors": ["Brown, K."],
            "year": 2019,
            "journal": "Journal B",
            "doi": "10.1/dl-review",
            "citations": 30,
            "keywords": ["DL", "Neural Networks"],
            "source": "wos",
        },
        {
            "title": "Blockchain in Finance",
            "abstract": "Applications of blockchain technology in fintech.",
            "authors": ["Garcia, M."],
            "year": 2020,
            "journal": "Journal C",
            "doi": "10.1/blockchain",
            "citations": 5,
            "keywords": ["Blockchain", "Finance"],
            "source": "scopus",
        },
    ])


# ─── Tests de Repositorio ────────────────────────────────────────────────────

class TestDocumentRepository:

    @pytest.mark.asyncio
    async def test_save_and_find_by_id(self, doc_repo):
        doc = Document(id="doc-001", title="Test Paper", project_id="proj-1")
        await doc_repo.save(doc)

        found = await doc_repo.find_by_id("doc-001")
        assert found is not None
        assert found.id == "doc-001"
        assert found.title == "Test Paper"

    @pytest.mark.asyncio
    async def test_find_by_id_returns_none_if_missing(self, doc_repo):
        result = await doc_repo.find_by_id("nonexistent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_bulk_insert_and_find_by_project(self, doc_repo, sample_df):
        inserted = await doc_repo.bulk_insert(sample_df, project_id="test-proj", status="raw")
        assert inserted == 3

        docs = await doc_repo.find_by_project("test-proj", status="raw")
        assert len(docs) == 3

    @pytest.mark.asyncio
    async def test_find_by_project_filters_by_status(self, doc_repo, sample_df):
        await doc_repo.bulk_insert(sample_df, project_id="test-proj", status="raw")

        # Pasar el primer documento a included
        docs = await doc_repo.find_by_project("test-proj", status="raw")
        await doc_repo.update_status(docs[0].id, "included")

        raw_docs = await doc_repo.find_by_project("test-proj", status="raw")
        included_docs = await doc_repo.find_by_project("test-proj", status="included")

        assert len(raw_docs) == 2
        assert len(included_docs) == 1

    @pytest.mark.asyncio
    async def test_update_status(self, doc_repo):
        doc = Document(id="doc-002", title="Paper to Update", project_id="proj-1", status="raw")
        await doc_repo.save(doc)

        await doc_repo.update_status("doc-002", "included")

        updated = await doc_repo.find_by_id("doc-002")
        assert updated.status == "included"

    @pytest.mark.asyncio
    async def test_count_by_status(self, doc_repo, sample_df):
        await doc_repo.bulk_insert(sample_df, project_id="test-proj", status="raw")
        docs = await doc_repo.find_by_project("test-proj", status="raw")

        # Excluir uno por año
        await doc_repo.update_status(docs[0].id, "excluded_year")

        counts = await doc_repo.count_by_status("test-proj")
        assert counts.get("raw", 0) == 2
        assert counts.get("excluded_year", 0) == 1

    @pytest.mark.asyncio
    async def test_get_projects(self, doc_repo, sample_df):
        await doc_repo.bulk_insert(sample_df, project_id="proj-a", status="raw")
        await doc_repo.bulk_insert(sample_df, project_id="proj-b", status="raw")

        projects = await doc_repo.get_projects()
        assert "proj-a" in projects
        assert "proj-b" in projects

    @pytest.mark.asyncio
    async def test_delete_document(self, doc_repo):
        doc = Document(id="doc-del", title="To Delete", project_id="proj-1")
        await doc_repo.save(doc)

        deleted = await doc_repo.delete("doc-del")
        assert deleted is True
        assert await doc_repo.find_by_id("doc-del") is None

    @pytest.mark.asyncio
    async def test_save_all(self, doc_repo):
        docs = [
            Document(id=f"doc-{i}", title=f"Paper {i}", project_id="proj-1")
            for i in range(5)
        ]
        count = await doc_repo.save_all(docs)
        assert count == 5
        all_docs = await doc_repo.find_by_project("proj-1")
        assert len(all_docs) == 5


# ─── Tests de Caso de Uso: ImportDocuments ───────────────────────────────────

class TestImportDocumentsUseCase:

    @pytest.mark.asyncio
    async def test_import_basic_flow(self, doc_repo, log_repo, sample_df):
        use_case = ImportDocumentsUseCase(doc_repo, log_repo)
        result = await use_case.execute(
            df=sample_df,
            project_id="proj-import",
            source="Scopus",
            filename="test.csv",
        )

        assert result.success is True
        assert result.records_identified == 3
        assert result.records_imported == 3

        # Verificar que están en la BD
        docs = await doc_repo.find_by_project("proj-import", status="raw")
        assert len(docs) == 3

    @pytest.mark.asyncio
    async def test_import_empty_df(self, doc_repo, log_repo):
        use_case = ImportDocumentsUseCase(doc_repo, log_repo)
        result = await use_case.execute(
            df=pd.DataFrame(),
            project_id="proj-empty",
            source="Scopus",
        )

        assert result.success is True
        assert result.records_identified == 0
        assert len(result.warnings) > 0

    @pytest.mark.asyncio
    async def test_import_registers_prisma_log(self, doc_repo, log_repo, sample_df):
        use_case = ImportDocumentsUseCase(doc_repo, log_repo)
        await use_case.execute(
            df=sample_df,
            project_id="proj-log",
            source="WoS",
            filename="wos_export.bib",
        )

        logs = await log_repo.find_by_project("proj-log")
        assert len(logs) == 1
        assert logs[0].platform == "WoS"
        assert logs[0].records_identified == 3


# ─── Tests de Caso de Uso: ProcessPrisma ─────────────────────────────────────

class TestProcessPrismaUseCase:

    @pytest.mark.asyncio
    async def test_filter_by_year(self, doc_repo, log_repo, sample_df):
        # Importar primero
        use_case_import = ImportDocumentsUseCase(doc_repo, log_repo)
        await use_case_import.execute(sample_df, project_id="proj-year", source="Scopus")

        # Filtrar: solo mantener 2020-2025
        use_case_prisma = ProcessPrismaUseCase(doc_repo)
        result = await use_case_prisma.filter_by_year(
            project_id="proj-year",
            min_year=2020,
            max_year=2025,
        )

        assert result.success is True
        # 2019 queda excluido → 1 excluido
        assert result.excluded_by_year == 1

        excluded = await doc_repo.find_by_project("proj-year", status="excluded_year")
        assert len(excluded) == 1
        assert excluded[0].year == 2019

    @pytest.mark.asyncio
    async def test_filter_by_keywords(self, doc_repo, log_repo, sample_df):
        use_case_import = ImportDocumentsUseCase(doc_repo, log_repo)
        await use_case_import.execute(sample_df, project_id="proj-kw", source="Scopus")

        use_case_prisma = ProcessPrismaUseCase(doc_repo)
        result = await use_case_prisma.filter_by_keywords(
            project_id="proj-kw",
            keywords=["blockchain"],
        )

        assert result.success is True
        assert result.excluded_by_keywords == 1

        excluded = await doc_repo.find_by_project("proj-kw", status="excluded_title_key")
        assert len(excluded) == 1
        assert "Blockchain" in excluded[0].title

    @pytest.mark.asyncio
    async def test_prisma_summary(self, doc_repo, log_repo, sample_df):
        use_case_import = ImportDocumentsUseCase(doc_repo, log_repo)
        await use_case_import.execute(sample_df, project_id="proj-summary", source="Scopus")

        # Simular proceso manual
        docs = await doc_repo.find_by_project("proj-summary", status="raw")
        await doc_repo.update_status(docs[0].id, "included")
        await doc_repo.update_status(docs[1].id, "excluded_abstract")

        use_case_prisma = ProcessPrismaUseCase(doc_repo)
        summary = await use_case_prisma.get_prisma_summary("proj-summary")

        assert summary["identified"] == 3
        assert summary["included"] == 1
        assert summary["steps"]["raw"] == 1
        assert summary["steps"]["excluded_abstract"] == 1


# ─── Test de Flujo Completo ───────────────────────────────────────────────────

class TestFullFlow:
    """
    Prueba el flujo completo:
    Importar → Filtrar año → Filtrar keywords → Cribado manual → Análisis.
    """

    @pytest.mark.asyncio
    async def test_complete_workflow(self, doc_repo, log_repo, sample_df):
        project_id = "proj-full"

        # 1. Importar
        import_uc = ImportDocumentsUseCase(doc_repo, log_repo)
        import_result = await import_uc.execute(sample_df, project_id, "Scopus", "test.csv")
        assert import_result.records_imported == 3

        # 2. Filtrar por año (excluir 2019)
        prisma_uc = ProcessPrismaUseCase(doc_repo)
        year_result = await prisma_uc.filter_by_year(project_id, min_year=2020, max_year=2025)
        assert year_result.excluded_by_year == 1

        # 3. Filtrar por keywords (excluir blockchain)
        kw_result = await prisma_uc.filter_by_keywords(project_id, ["blockchain"])
        assert kw_result.excluded_by_keywords == 1

        # 4. Incluir manualmente el restante
        remaining = await doc_repo.find_by_project(project_id, status="raw")
        assert len(remaining) == 1
        await doc_repo.update_status(remaining[0].id, "included")

        # 5. Verificar resumen final
        summary = await prisma_uc.get_prisma_summary(project_id)
        assert summary["included"] == 1
        assert summary["steps"]["excluded_year"] == 1
        assert summary["steps"]["excluded_title_key"] == 1
        assert summary["steps"]["raw"] == 0
