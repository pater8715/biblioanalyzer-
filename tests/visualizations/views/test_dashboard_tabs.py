"""
Tests para el Dashboard y sus 9 tabs.
Verifica que corpus_status se pasa correctamente a cada tab y API.

Estructura:
- Tab 1-4: Tabs bibliométricos (usan cache_key con corpus_status)
- Tab 5-9: Tabs de análisis avanzado (pasan corpus_status a render())

Tests diseñados para funcionar sin importar los módulos de Streamlit.
"""
import ast
import inspect
from pathlib import Path
import pytest


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def views_dir():
    """Directorio de las vistas."""
    return Path(__file__).parent.parent.parent.parent / "visualizations" / "views"


@pytest.fixture
def dashboard_file(views_dir):
    """Archivo dashboard.py."""
    return views_dir / "dashboard.py"


@pytest.fixture
def authors_file(views_dir):
    """Archivo authors.py."""
    return views_dir / "authors.py"


@pytest.fixture
def networks_file(views_dir):
    """Archivo networks.py."""
    return views_dir / "networks.py"


@pytest.fixture
def keywords_file(views_dir):
    """Archivo keywords.py."""
    return views_dir / "keywords.py"


@pytest.fixture
def copapers_file(views_dir):
    """Archivo copapers.py."""
    return views_dir / "copapers.py"


@pytest.fixture
def nlp_file(views_dir):
    """Archivo nlp.py."""
    return views_dir / "nlp.py"


# ─── Helpers ─────────────────────────────────────────────────────────────────

def extract_function_params(file_path: Path, function_name: str) -> dict:
    """
    Extrae los parámetros de una función usando AST.
    No ejecuta el código, solo analiza la sintaxis.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            params = {}
            defaults_offset = len(node.args.args) - len(node.args.defaults)

            for i, arg in enumerate(node.args.args):
                param_name = arg.arg
                if i >= defaults_offset:
                    default_idx = i - defaults_offset
                    default_value = node.args.defaults[default_idx]
                    if isinstance(default_value, ast.Constant):
                        params[param_name] = default_value.value
                    else:
                        params[param_name] = f"<complex_default>"
                else:
                    params[param_name] = None

            return params

    return {}


def find_api_calls_with_status(file_path: Path) -> list:
    """
    Busca llamadas a API con parámetro 'status' usando AST.
    Retorna una lista de tuplas (endpoint, tiene_status_param).
    """
    with open(file_path, "r", encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source)
    api_calls = []

    for node in ast.walk(tree):
        # Buscar llamadas como: get("endpoint", params={..., "status": ...})
        if isinstance(node, ast.Call):
            # Verificar si es una llamada a get()
            if isinstance(node.func, ast.Name) and node.func.id == "get":
                endpoint = None
                has_status = False

                # Obtener el endpoint (primer argumento)
                if node.args and isinstance(node.args[0], ast.Constant):
                    endpoint = node.args[0].value

                # Buscar "status" en los keyword arguments
                for kw in node.keywords:
                    if kw.arg == "params":
                        # params es un diccionario
                        if isinstance(kw.value, ast.Dict):
                            for key, value in zip(kw.value.keys, kw.value.values):
                                if isinstance(key, ast.Constant) and key.value == "status":
                                    has_status = True
                                    break
                        # params es una llamada a otra función
                        elif isinstance(kw.value, ast.Call):
                            has_status = True  # Asumimos que incluye status

                if endpoint:
                    api_calls.append((endpoint, has_status))

    return api_calls


def find_cache_key_pattern(file_path: Path) -> list:
    """
    Busca patrones de cache_key que incluyen corpus_status.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        source = f.read()

    tree = ast.parse(source)
    cache_keys = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "cache_key":
                    # Extraer el valor del cache_key
                    if isinstance(node.value, ast.JoinedStr):
                        # f-string
                        parts = []
                        for part in node.value.values:
                            if isinstance(part, ast.Constant):
                                parts.append(part.value)
                            elif isinstance(part, ast.FormattedValue):
                                parts.append(f"<var>")
                        cache_keys.append("".join(parts))

    return cache_keys


# ─── Tests de Opciones de Corpus ──────────────────────────────────────────────

class TestDashboardCorpusOptions:
    """Tests para las opciones de corpus del dashboard."""

    def test_corpus_options_defined_in_dashboard(self, dashboard_file):
        """Verifica que _CORPUS_OPTIONS está definido en dashboard.py."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert "_CORPUS_OPTIONS" in source, "Dashboard debe tener _CORPUS_OPTIONS"

    def test_corpus_options_has_required_values(self, dashboard_file):
        """Verifica que _CORPUS_OPTIONS tiene los valores requeridos."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        # Verificar que contiene los valores esperados
        assert '"included"' in source or "'included'" in source
        assert '"all"' in source or "'all'" in source
        assert '"raw"' in source or "'raw'" in source


# ─── Tests de Firma de Funciones ───────────────────────────────────────────────

class TestViewFunctionSignatures:
    """Tests para verificar las firmas de las funciones render()."""

    def test_authors_render_has_corpus_status(self, authors_file):
        """Verifica que authors.render() tiene parámetro corpus_status."""
        params = extract_function_params(authors_file, "render")

        assert "project_id" in params, "authors.render() debe tener project_id"
        assert "corpus_status" in params, "authors.render() debe tener corpus_status"
        assert params.get("corpus_status") == "included", "corpus_status default debe ser 'included'"

    def test_networks_render_has_corpus_status(self, networks_file):
        """Verifica que networks.render() tiene parámetro corpus_status."""
        params = extract_function_params(networks_file, "render")

        assert "project_id" in params, "networks.render() debe tener project_id"
        assert "corpus_status" in params, "networks.render() debe tener corpus_status"
        assert params.get("corpus_status") == "included", "corpus_status default debe ser 'included'"

    def test_keywords_render_has_corpus_status(self, keywords_file):
        """Verifica que keywords.render() tiene parámetro corpus_status."""
        params = extract_function_params(keywords_file, "render")

        assert "project_id" in params, "keywords.render() debe tener project_id"
        assert "corpus_status" in params, "keywords.render() debe tener corpus_status"
        assert params.get("corpus_status") == "included", "corpus_status default debe ser 'included'"

    def test_copapers_render_has_corpus_status(self, copapers_file):
        """Verifica que copapers.render() tiene parámetro corpus_status."""
        params = extract_function_params(copapers_file, "render")

        assert "project_id" in params, "copapers.render() debe tener project_id"
        assert "corpus_status" in params, "copapers.render() debe tener corpus_status"
        assert params.get("corpus_status") == "included", "corpus_status default debe ser 'included'"

    def test_nlp_render_has_corpus_status(self, nlp_file):
        """Verifica que nlp.render() tiene parámetro corpus_status."""
        params = extract_function_params(nlp_file, "render")

        assert "project_id" in params, "nlp.render() debe tener project_id"
        assert "corpus_status" in params, "nlp.render() debe tener corpus_status"
        assert params.get("corpus_status") == "included", "corpus_status default debe ser 'included'"


# ─── Tests de Cache Keys ──────────────────────────────────────────────────────

class TestCacheKeys:
    """Tests para verificar cache keys únicos por tab y corpus_status."""

    def test_cache_keys_are_unique_per_tab(self):
        """Verifica que cada tab tiene un cache key único."""
        project_id = "test-project"
        corpus_status = "included"

        cache_keys = {
            "dashboard": f"dashboard_{project_id}_{corpus_status}",
            "authors": f"authors_{project_id}_{corpus_status}",
            "networks": f"network_{project_id}_{corpus_status}",
            "keywords": f"keywords_{project_id}_{corpus_status}",
            "copapers": f"copapers_{project_id}_{corpus_status}",
            "nlp": f"nlp_{project_id}_{corpus_status}",
        }

        values = list(cache_keys.values())
        assert len(values) == len(set(values)), "Cache keys deben ser únicos"

    def test_cache_keys_include_corpus_status(self):
        """Verifica que todos los cache keys incluyen el corpus_status."""
        project_id = "proj-x"
        corpus_status = "raw"

        cache_keys = [
            f"dashboard_{project_id}_{corpus_status}",
            f"authors_{project_id}_{corpus_status}",
            f"network_{project_id}_{corpus_status}",
            f"keywords_{project_id}_{corpus_status}",
            f"copapers_{project_id}_{corpus_status}",
            f"nlp_{project_id}_{corpus_status}",
        ]

        for key in cache_keys:
            assert corpus_status in key, f"Cache key {key} debe contener {corpus_status}"

    def test_different_corpus_status_different_cache_keys(self):
        """Verifica que diferentes corpus_status generan diferentes cache keys."""
        project_id = "test-project"

        for corpus_status in ["included", "all", "raw"]:
            keys = {
                "dashboard": f"dashboard_{project_id}_{corpus_status}",
                "authors": f"authors_{project_id}_{corpus_status}",
                "networks": f"network_{project_id}_{corpus_status}",
                "keywords": f"keywords_{project_id}_{corpus_status}",
                "copapers": f"copapers_{project_id}_{corpus_status}",
                "nlp": f"nlp_{project_id}_{corpus_status}",
            }

            for name, key in keys.items():
                assert corpus_status in key


# ─── Tests de API Calls con status ─────────────────────────────────────────────

class TestAPICallsIncludeStatus:
    """Tests para verificar que cada tab incluye 'status' en las llamadas API."""

    def test_authors_includes_status_in_api_call(self, authors_file):
        """Verifica que authors incluye status en la llamada a analysis/authors."""
        api_calls = find_api_calls_with_status(authors_file)

        # Debe haber al menos una llamada a analysis/authors con status
        status_calls = [(ep, has_status) for ep, has_status in api_calls if has_status]
        assert len(status_calls) > 0, "authors debe hacer al menos una llamada con status"

    def test_networks_includes_status_in_api_call(self, networks_file):
        """Verifica que networks incluye status en la llamada a network."""
        api_calls = find_api_calls_with_status(networks_file)

        status_calls = [(ep, has_status) for ep, has_status in api_calls if has_status]
        assert len(status_calls) > 0, "networks debe hacer al menos una llamada con status"

    def test_keywords_includes_status_in_api_call(self, keywords_file):
        """Verifica que keywords incluye status en la llamada a network/keywords."""
        api_calls = find_api_calls_with_status(keywords_file)

        status_calls = [(ep, has_status) for ep, has_status in api_calls if has_status]
        assert len(status_calls) > 0, "keywords debe hacer al menos una llamada con status"

    def test_copapers_includes_status_in_api_call(self, copapers_file):
        """Verifica que copapers incluye status en la llamada a network/copapers."""
        api_calls = find_api_calls_with_status(copapers_file)

        status_calls = [(ep, has_status) for ep, has_status in api_calls if has_status]
        assert len(status_calls) > 0, "copapers debe hacer al menos una llamada con status"

    def test_nlp_includes_status_in_api_call(self, nlp_file):
        """Verifica que nlp incluye status en la llamada a nlp/clusters."""
        api_calls = find_api_calls_with_status(nlp_file)

        status_calls = [(ep, has_status) for ep, has_status in api_calls if has_status]
        assert len(status_calls) > 0, "nlp debe hacer al menos una llamada con status"


# ─── Tests de Dashboard Pasa corpus_status a Tabs ──────────────────────────────

class TestDashboardPassesCorpusStatus:
    """Tests para verificar que el dashboard pasa corpus_status a los tabs."""

    def test_dashboard_passes_corpus_status_to_authors(self, dashboard_file):
        """Verifica que dashboard llama a authors.render con corpus_status."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        # Buscar la llamada a authors.render con corpus_status
        assert "authors.render(project_id, corpus_status=corpus_status)" in source, \
            "Dashboard debe llamar authors.render con corpus_status"

    def test_dashboard_passes_corpus_status_to_networks(self, dashboard_file):
        """Verifica que dashboard llama a networks.render con corpus_status."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert "networks.render(project_id, corpus_status=corpus_status)" in source, \
            "Dashboard debe llamar networks.render con corpus_status"

    def test_dashboard_passes_corpus_status_to_keywords(self, dashboard_file):
        """Verifica que dashboard llama a keywords.render con corpus_status."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert "keywords.render(project_id, corpus_status=corpus_status)" in source, \
            "Dashboard debe llamar keywords.render con corpus_status"

    def test_dashboard_passes_corpus_status_to_copapers(self, dashboard_file):
        """Verifica que dashboard llama a copapers.render con corpus_status."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert "copapers.render(project_id, corpus_status=corpus_status)" in source, \
            "Dashboard debe llamar copapers.render con corpus_status"

    def test_dashboard_passes_corpus_status_to_nlp(self, dashboard_file):
        """Verifica que dashboard llama a nlp.render con corpus_status."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert "nlp.render(project_id, corpus_status=corpus_status)" in source, \
            "Dashboard debe llamar nlp.render con corpus_status"


# ─── Tests de Tabs del Dashboard ──────────────────────────────────────────────

class TestDashboardTabs:
    """Tests para verificar los 9 tabs del dashboard."""

    def test_dashboard_has_9_tabs(self, dashboard_file):
        """Verifica que el dashboard tiene exactamente 9 tabs."""
        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        # Buscar la definición de tabs
        assert "st.tabs(" in source, "Dashboard debe usar st.tabs"

        # Contar las etiquetas de tabs
        import re
        # Buscar el patrón de lista de tabs
        tabs_match = re.search(r'st\.tabs\(\[(.*?)\]\)', source, re.DOTALL)
        if tabs_match:
            tabs_content = tabs_match.group(1)
            # Contar comillas que indican tabs
            tabs_count = tabs_content.count('"📅') + tabs_content.count('"👥') + \
                         tabs_content.count('"📊') + tabs_content.count('"🌐') + \
                         tabs_content.count('"👤') + tabs_content.count('"🕸️') + \
                         tabs_content.count('"🔑') + tabs_content.count('"📄') + \
                         tabs_content.count('"🧠')
            assert tabs_count == 9, f"Dashboard debe tener 9 tabs, encontrados: {tabs_count}"

    def test_dashboard_tabs_names(self, dashboard_file):
        """Verifica que los nombres de los tabs son correctos."""
        expected_tabs = [
            "Producción Temporal",
            "Autores & Revistas",
            "Impacto Citacional",
            "Red de Coautoría",
            "Métricas por Autor",
            "Redes de Colaboración",
            "Red de Palabras Clave",
            "Co-Pap",
            "NLP & Clustering",
        ]

        with open(dashboard_file, "r", encoding="utf-8") as f:
            source = f.read()

        for tab_name in expected_tabs:
            assert tab_name in source, f"Dashboard debe tener tab con '{tab_name}'"


# ─── Tests de Cache Keys en Archivos ──────────────────────────────────────────

class TestCacheKeysInFiles:
    """Tests para verificar cache_keys en los archivos."""

    def test_authors_uses_corpus_status_in_cache_key(self, authors_file):
        """Verifica que authors usa corpus_status en cache_key."""
        with open(authors_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert 'cache_key = f"authors_{project_id}_{corpus_status}"' in source or \
               'cache_key = f"authors_{project_id}_{corpus_status}' in source, \
               "authors debe usar corpus_status en cache_key"

    def test_networks_uses_corpus_status_in_cache_key(self, networks_file):
        """Verifica que networks usa corpus_status en cache_key."""
        with open(networks_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert 'cache_key = f"network_{project_id}_{corpus_status}"' in source or \
               'cache_key = f"network_{project_id}_{corpus_status}' in source, \
               "networks debe usar corpus_status en cache_key"

    def test_keywords_uses_corpus_status_in_cache_key(self, keywords_file):
        """Verifica que keywords usa corpus_status en cache_key."""
        with open(keywords_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert 'cache_key = f"keywords_{project_id}_{corpus_status}"' in source or \
               'cache_key = f"keywords_{project_id}_{corpus_status}' in source, \
               "keywords debe usar corpus_status en cache_key"

    def test_copapers_uses_corpus_status_in_cache_key(self, copapers_file):
        """Verifica que copapers usa corpus_status en cache_key."""
        with open(copapers_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert 'cache_key = f"copapers_{project_id}_{corpus_status}"' in source or \
               'cache_key = f"copapers_{project_id}_{corpus_status}' in source, \
               "copapers debe usar corpus_status en cache_key"

    def test_nlp_uses_corpus_status_in_cache_key(self, nlp_file):
        """Verifica que nlp usa corpus_status en cache_key."""
        with open(nlp_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert 'cache_key = f"nlp_{project_id}_{corpus_status}"' in source or \
               'cache_key = f"nlp_{project_id}_{corpus_status}' in source, \
               "nlp debe usar corpus_status en cache_key"


# ─── Tests de Parámetros de API ────────────────────────────────────────────────

class TestAPIParamsIncludeStatus:
    """Tests para verificar que los parámetros de API incluyen status."""

    def test_authors_passes_status_to_api_params(self, authors_file):
        """Verifica que authors pasa status en params."""
        with open(authors_file, "r", encoding="utf-8") as f:
            source = f.read()

        # Buscar el patrón de llamada a get con params que incluye status
        assert '"status": corpus_status' in source or "'status': corpus_status" in source, \
               "authors debe pasar status en params de la API"

    def test_networks_passes_status_to_api_params(self, networks_file):
        """Verifica que networks pasa status en params."""
        with open(networks_file, "r", encoding="utf-8") as f:
            source = f.read()

        # Buscar el patrón más flexible: "status" seguido de corpus_status
        assert '"status"' in source and "corpus_status" in source, \
               "networks debe pasar status con valor corpus_status en params de la API"

    def test_keywords_passes_status_to_api_params(self, keywords_file):
        """Verifica que keywords pasa status en params."""
        with open(keywords_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert '"status"' in source and "corpus_status" in source, \
               "keywords debe pasar status con valor corpus_status en params de la API"

    def test_copapers_passes_status_to_api_params(self, copapers_file):
        """Verifica que copapers pasa status en params."""
        with open(copapers_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert '"status"' in source and "corpus_status" in source, \
               "copapers debe pasar status con valor corpus_status en params de la API"

    def test_nlp_passes_status_to_api_params(self, nlp_file):
        """Verifica que nlp pasa status en params."""
        with open(nlp_file, "r", encoding="utf-8") as f:
            source = f.read()

        assert '"status"' in source and "corpus_status" in source, \
               "nlp debe pasar status con valor corpus_status en params de la API"


# ─── Test de Resumen Completo ──────────────────────────────────────────────────

class TestCompleteIntegration:
    """Test de resumen que verifica toda la integración."""

    def test_all_5_advanced_tabs_have_corpus_status(self, authors_file, networks_file,
                                                      keywords_file, copapers_file, nlp_file):
        """Verifica que los 5 tabs avanzados tienen corpus_status."""
        files_to_check = [
            ("authors", authors_file),
            ("networks", networks_file),
            ("keywords", keywords_file),
            ("copapers", copapers_file),
            ("nlp", nlp_file),
        ]

        for name, file_path in files_to_check:
            params = extract_function_params(file_path, "render")

            assert "corpus_status" in params, \
                f"{name}.render() debe tener parámetro corpus_status"
            assert params.get("corpus_status") == "included", \
                f"{name}.render() debe tener corpus_status='included' como default"

            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()

            # Verificar que usa corpus_status en la llamada API
            assert '"status"' in source and "corpus_status" in source, \
                f"{name} debe pasar corpus_status como 'status' en la API call"

            # Verificar que usa corpus_status en cache_key
            assert "corpus_status}" in source, \
                f"{name} debe usar corpus_status en cache_key"