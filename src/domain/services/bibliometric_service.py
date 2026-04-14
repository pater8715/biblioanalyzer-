"""
Bibliometric Service - Domain Layer

Servicio de dominio para cálculo de indicadores bibliométricos.
No depende de frameworks externos, solo usa pandas/numpy para cálculos.

Regla hexagonal: Este servicio pertenece al dominio y no debe
importar nada de infrastructure.
"""
import math
import re
import pandas as pd
import numpy as np
from collections import defaultdict
from typing import Dict, Any, List, Tuple
from domain.entities.author import Author


def _explode_authors(documents: pd.DataFrame) -> List[Tuple[str, int]]:
    """
    Devuelve una lista de tuplas (autor, citaciones) expandiendo
    la columna 'authors' (lista) de cada fila a filas individuales.
    """
    pairs = []
    for _, row in documents.iterrows():
        authors = row.get('authors', [])
        cites = int(row.get('citations', 0)) if pd.notna(row.get('citations')) else 0
        if isinstance(authors, list):
            for a in authors:
                a_clean = str(a).strip()
                if a_clean:
                    pairs.append((a_clean, cites))
        elif isinstance(authors, str) and authors.strip():
            pairs.append((authors.strip(), cites))
    return pairs


def _compute_h_index(citation_list: List[int]) -> int:
    """Calcula el índice H para una lista de citaciones."""
    cites = sorted(citation_list, reverse=True)
    return sum(1 for i, x in enumerate(cites) if x >= i + 1)


def _compute_g_index(citation_list: List[int]) -> int:
    """
    Calcula el índice G: el mayor número g tal que los g artículos
    más citados recibieron acumulativamente al menos g² citas.
    """
    cites = sorted(citation_list, reverse=True)
    cumsum = 0
    g = 0
    for i, c in enumerate(cites):
        cumsum += c
        if cumsum >= (i + 1) ** 2:
            g = i + 1
    return g


class BibliometricCalculator:
    """
    Calculadora de indicadores bibliométricos.

    Servicio de dominio que encapsula la lógica de cálculo
    de métricas bibliométricas estándar.
    """

    @staticmethod
    def calculate_yearly_distribution(documents: pd.DataFrame) -> dict:
        """Distribución anual de publicaciones."""
        if 'year' not in documents.columns:
            return {}
        docs = documents.dropna(subset=['year'])
        docs = docs[docs['year'] > 0]
        distribution = docs['year'].astype(int).value_counts().sort_index()
        return distribution.to_dict()

    @staticmethod
    def calculate_citation_impact(documents: pd.DataFrame) -> dict:
        """Indicadores globales de impacto."""
        if 'citations' not in documents.columns or documents.empty:
            return {
                "average_citations": 0,
                "total_citations": 0,
                "citation_rate": 0,
                "h_index": 0,
                "g_index": 0
            }

        citations_series = pd.to_numeric(documents['citations'], errors='coerce').fillna(0)
        cites_list = citations_series.tolist()

        h_index = _compute_h_index(cites_list)
        g_index = _compute_g_index(cites_list)
        avg_citations = citations_series.mean()
        if pd.isna(avg_citations):
            avg_citations = 0

        median_citations = float(citations_series.median()) if not citations_series.empty else 0.0
        uncited = int((citations_series == 0).sum())
        i10 = int((citations_series >= 10).sum())

        return {
            "average_citations":  round(float(avg_citations), 4),
            "median_citations":   round(median_citations, 4),
            "total_citations":    int(citations_series.sum()),
            "h_index":            h_index,
            "g_index":            g_index,
            "i10_index":          i10,
            "uncited_documents":  uncited,
            "uncited_percentage": round(uncited / len(documents) * 100, 2) if len(documents) > 0 else 0.0,
        }

    @staticmethod
    def calculate_top_authors(documents: pd.DataFrame, top_n: int = 10) -> dict:
        """Autores más productivos (por número de publicaciones)."""
        if 'authors' not in documents.columns or documents.empty:
            return {}

        all_authors = []
        for auth_list in documents['authors']:
            if isinstance(auth_list, list):
                all_authors.extend([str(a).strip() for a in auth_list if a])
            elif isinstance(auth_list, str) and auth_list.strip():
                all_authors.append(auth_list.strip())

        if not all_authors:
            return {}

        author_counts = pd.Series(all_authors).value_counts().head(top_n)
        return author_counts.to_dict()

    @staticmethod
    def calculate_top_journals(documents: pd.DataFrame, top_n: int = 10) -> dict:
        """Revistas con más publicaciones."""
        if 'journal' not in documents.columns or documents.empty:
            return {}
        journal_counts = documents['journal'].replace('', np.nan).dropna().value_counts().head(top_n)
        return journal_counts.to_dict()

    @staticmethod
    def calculate_author_h_index(documents: pd.DataFrame, top_n: int = 20) -> Dict[str, Dict[str, Any]]:
        """
        Calcula el H-index y G-index de cada autor individual.
        Retorna un dict ordenado por h_index descendente.
        """
        if 'authors' not in documents.columns or 'citations' not in documents.columns or documents.empty:
            return {}

        author_cites: Dict[str, List[int]] = defaultdict(list)
        pairs = _explode_authors(documents)
        for author, cites in pairs:
            author_cites[author].append(cites)

        results = {}
        for author, cites_list in author_cites.items():
            results[author] = {
                "h_index":         _compute_h_index(cites_list),
                "g_index":         _compute_g_index(cites_list),
                "i10_index":       sum(1 for c in cites_list if c >= 10),
                "total_papers":    len(cites_list),
                "total_citations": sum(cites_list),
            }

        sorted_results = dict(
            sorted(results.items(), key=lambda x: (x[1]["h_index"], x[1]["total_citations"]), reverse=True)[:top_n]
        )
        return sorted_results

    @staticmethod
    def calculate_citations_per_author(documents: pd.DataFrame, top_n: int = 10) -> dict:
        """Citas acumuladas por autor."""
        if 'authors' not in documents.columns or 'citations' not in documents.columns or documents.empty:
            return {}

        author_cites: Dict[str, int] = defaultdict(int)
        pairs = _explode_authors(documents)
        for author, cites in pairs:
            author_cites[author] += cites

        sorted_authors = sorted(author_cites.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return dict(sorted_authors)

    @staticmethod
    def calculate_citation_distribution(documents: pd.DataFrame) -> Dict[str, int]:
        """Distribución de citaciones por bandas."""
        if 'citations' not in documents.columns or documents.empty:
            return {}

        citations = pd.to_numeric(documents['citations'], errors='coerce').fillna(0).astype(int)

        bins = [0, 1, 6, 21, 51, 101, 501, float('inf')]
        labels = ["0 citas", "1-5 citas", "6-20 citas", "21-50 citas", "51-100 citas", "101-500 citas", "500+ citas"]

        distribution = pd.cut(citations, bins=bins, labels=labels, right=False).value_counts()
        result = {}
        for label in labels:
            count = int(distribution.get(label, 0))
            if count > 0:
                result[label] = count
        return result

    @staticmethod
    def calculate_yearly_citation_distribution(documents: pd.DataFrame) -> dict:
        """Distribución de citas recibidas agrupadas por año de publicación."""
        if 'year' not in documents.columns or 'citations' not in documents.columns or documents.empty:
            return {}

        docs = documents.dropna(subset=['year']).copy()
        docs = docs[docs['year'] > 0]
        docs['citations'] = pd.to_numeric(docs['citations'], errors='coerce').fillna(0)

        yearly_cites = docs.groupby(docs['year'].astype(int))['citations'].sum().sort_index()
        return yearly_cites.to_dict()

    @staticmethod
    def calculate_collaboration_index(documents: pd.DataFrame) -> dict:
        """
        Índice de colaboración y distribución de autoría por documento.

        Retorna:
          - collaboration_index: promedio de autores por documento
          - single_author_pct: % de documentos con un solo autor
          - multi_author_pct: % de documentos con más de un autor
          - max_authors_in_doc: máximo de autores en un documento
        """
        if 'authors' not in documents.columns or documents.empty:
            return {
                "collaboration_index": 0.0,
                "mean_authors_per_doc": 0.0,
                "single_author_pct": 0.0,
                "multi_author_pct": 0.0,
                "max_authors_in_doc": 0,
            }

        authors_per_doc = documents['authors'].apply(
            lambda x: len(x) if isinstance(x, list) and len(x) > 0 else 1
        )

        return {
            "collaboration_index": round(float(authors_per_doc.mean()), 2),
            "mean_authors_per_doc": round(float(authors_per_doc.mean()), 2),
            "single_author_pct": round(float((authors_per_doc == 1).mean() * 100), 2),
            "multi_author_pct": round(float((authors_per_doc > 1).mean() * 100), 2),
            "max_authors_in_doc": int(authors_per_doc.max()),
        }

    @staticmethod
    def calculate_bradford_zones(documents: pd.DataFrame) -> dict:
        """
        Aplica la Ley de Bradford (1934) para identificar el núcleo de revistas.

        Divide las revistas en 3 zonas con producción equivalente (~1/3 de docs c/u):
          - Zona 1 (núcleo): pocas revistas, alta concentración
          - Zona 2: revistas intermedias
          - Zona 3 (cola): larga cola de revistas poco productivas

        Retorna zonas, Bradford multiplier y lista del núcleo.
        """
        if 'journal' not in documents.columns or documents.empty:
            return {}

        journal_counts = (
            documents['journal']
            .replace('', np.nan)
            .dropna()
            .value_counts()
        )
        if journal_counts.empty:
            return {}

        total = int(journal_counts.sum())
        target_per_zone = total / 3

        zone_journals: Dict[int, List[dict]] = {1: [], 2: [], 3: []}
        cumulative = 0
        current_zone = 1

        for journal, count in journal_counts.items():
            if current_zone < 3 and cumulative >= target_per_zone * current_zone:
                current_zone += 1
            zone_journals[current_zone].append({"journal": str(journal), "count": int(count)})
            cumulative += int(count)

        zones_summary = {}
        for z in [1, 2, 3]:
            jlist = zone_journals[z]
            zones_summary[f"zone_{z}"] = {
                "journals": jlist,
                "journal_count": len(jlist),
                "document_count": int(sum(j["count"] for j in jlist)),
            }

        z1 = zones_summary["zone_1"]["journal_count"]
        z2 = zones_summary["zone_2"]["journal_count"]
        z3 = zones_summary["zone_3"]["journal_count"]
        bradford_multiplier = round(z2 / z1, 2) if z1 > 0 else 0.0

        return {
            "zones": zones_summary,
            "total_journals": int(len(journal_counts)),
            "total_documents": total,
            "bradford_multiplier": bradford_multiplier,
            "core_journals": [j["journal"] for j in zone_journals[1]],
        }

    @staticmethod
    def calculate_lotka_distribution(documents: pd.DataFrame) -> dict:
        """
        Aplica la Ley de Lotka (1926) a la productividad de autores.

        Calcula la distribución observada de autores por número de publicaciones
        y la compara con la predicción de Lotka: f(n) ≈ A₁ / n².

        Retorna distribución observada vs predicha y métricas de productividad.
        """
        if 'authors' not in documents.columns or documents.empty:
            return {}

        author_paper_count: Dict[str, int] = defaultdict(int)
        for _, row in documents.iterrows():
            authors = row.get('authors', [])
            if isinstance(authors, list):
                for a in authors:
                    a_clean = str(a).strip()
                    if a_clean:
                        author_paper_count[a_clean] += 1

        if not author_paper_count:
            return {}

        count_freq: Dict[int, int] = defaultdict(int)
        for n in author_paper_count.values():
            count_freq[n] += 1

        total_authors = len(author_paper_count)
        single_authors = count_freq.get(1, 0)
        max_n = max(count_freq.keys())

        # Predicción de Lotka: f(n) = A₁ / n² (exponente a=2 clásico)
        observed = []
        predicted = []
        for n in range(1, min(max_n + 1, 21)):
            obs = count_freq.get(n, 0)
            pred = round(single_authors / (n ** 2), 2)
            observed.append({
                "n": n,
                "authors": obs,
                "percentage": round(obs / total_authors * 100, 2),
            })
            predicted.append({
                "n": n,
                "expected_authors": pred,
                "expected_pct": round(pred / total_authors * 100, 2) if total_authors > 0 else 0.0,
            })

        return {
            "total_authors": total_authors,
            "single_publication_authors": single_authors,
            "single_publication_pct": round(single_authors / total_authors * 100, 2) if total_authors > 0 else 0.0,
            "max_publications_by_author": max_n,
            "observed": observed,
            "predicted": predicted,
            "lotka_exponent": 2.0,
        }

    @staticmethod
    def calculate_journal_quartiles(documents: pd.DataFrame, sjr_adapter) -> dict:
        """
        Cruza las revistas del corpus con el SJR para obtener distribución
        por cuartiles Q1/Q2/Q3/Q4 y lista de revistas con su cuartil.

        Args:
            documents:   DataFrame con columna 'journal' (y opcionalmente 'issn').
            sjr_adapter: Instancia de SJRAdapter (infrastructure).

        Retorna:
            - distribution: {'Q1': n, 'Q2': n, 'Q3': n, 'Q4': n, 'unknown': n}
            - coverage_pct: % de revistas del corpus encontradas en SJR
            - journals:     lista de dicts {journal, quartile, sjr}
            - top_q1:       las 10 revistas Q1 con mayor SJR del corpus
        """
        if 'journal' not in documents.columns or documents.empty:
            return {}

        journal_series = (
            documents['journal']
            .replace('', np.nan)
            .dropna()
        )
        if journal_series.empty:
            return {}

        journal_counts = journal_series.value_counts()
        distribution = {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0, "unknown": 0}
        journals_detail = []
        found = 0

        for journal, count in journal_counts.items():
            match = sjr_adapter.lookup(str(journal))
            if match:
                q = match["quartile"]
                quartile = q if q in ("Q1", "Q2", "Q3", "Q4") else "unknown"
                found += 1
            else:
                quartile = "unknown"

            distribution[quartile] += int(count)
            journals_detail.append({
                "journal":  str(journal),
                "count":    int(count),
                "quartile": quartile,
                "sjr":      match["sjr"] if match else 0.0,
            })

        total_journals = len(journal_counts)
        coverage_pct = round(found / total_journals * 100, 1) if total_journals > 0 else 0.0

        top_q1 = sorted(
            [j for j in journals_detail if j["quartile"] == "Q1"],
            key=lambda x: x["sjr"],
            reverse=True,
        )[:10]

        return {
            "distribution":  distribution,
            "coverage_pct":  coverage_pct,
            "total_journals": total_journals,
            "journals":      journals_detail,
            "top_q1":        top_q1,
        }

    @staticmethod
    def calculate_country_distribution(documents: pd.DataFrame, top_n: int = 30) -> dict:
        """
        Distribución de producción científica por país.

        Intenta extraer el país de (en orden de prioridad):
          1. Columna 'country' directa (presente en algunos exports de Scopus/WoS)
          2. Último segmento de la columna 'institution' (formato "Inst, Ciudad, País")

        Retorna conteo de documentos por país (un documento puede aportar
        a varios países si tiene autores de múltiples afiliaciones).
        """
        if documents.empty:
            return {}

        countries: List[str] = []

        if 'country' in documents.columns:
            for val in documents['country'].dropna():
                val = str(val).strip()
                if not val:
                    continue
                for c in re.split(r'[;|]', val):
                    c = c.strip()
                    if c and c.lower() != 'nan':
                        countries.append(c)

        elif 'institution' in documents.columns:
            for val in documents['institution'].dropna():
                val = str(val).strip()
                if not val or val.lower() == 'nan':
                    continue
                # Scopus: "Institution, City, Country; Institution2, City2, Country2"
                for affil in val.split(';'):
                    parts = [p.strip() for p in affil.split(',') if p.strip()]
                    if parts:
                        countries.append(parts[-1])

        if not countries:
            return {}

        country_counts = pd.Series(countries).value_counts().head(top_n)
        return country_counts.to_dict()

    @staticmethod
    def generate_recommendations(documents: pd.DataFrame, network_density: float = 0.0) -> List[str]:
        """Genera sugerencias automáticas de análisis."""
        recommendations = []

        if documents.empty:
            return ["Carga al menos un archivo de datos para obtener recomendaciones."]

        n_docs = len(documents)

        if 'year' in documents.columns:
            years = documents['year'].dropna().unique()
            year_span = int(years.max() - years.min()) if len(years) > 1 else 0
            if year_span > 5:
                recommendations.append(
                    f"📅 Análisis temporal recomendado: tu corpus abarca {year_span} años de producción científica."
                )

        if network_density > 0.10:
            recommendations.append(
                f"🕸️ Densidad de red de coautoría ({network_density:.1%}): se recomienda análisis de red y detección de comunidades."
            )

        if 'keywords' in documents.columns:
            all_kw = []
            for kw_list in documents['keywords']:
                if isinstance(kw_list, list):
                    all_kw.extend(kw_list)
            unique_kw = set(k.strip().lower() for k in all_kw if k and k.strip())
            if len(unique_kw) > 50:
                recommendations.append(
                    f"🔬 {len(unique_kw)} palabras clave únicas detectadas: se recomienda clasificación temática con NLP."
                )

        if 'institution' in documents.columns:
            institutions = documents['institution'].replace('', np.nan).dropna().unique()
            if len(institutions) > 3:
                recommendations.append(
                    f"🏛️ {len(institutions)} instituciones detectadas: se recomienda comparación inter-institucional."
                )

        if not recommendations:
            recommendations.append("✅ Dataset básico cargado. Carga más documentos para obtener recomendaciones avanzadas.")

        return recommendations


# Funciones de compatibilidad para imports existentes
calculate_yearly_distribution       = BibliometricCalculator.calculate_yearly_distribution
calculate_citation_impact           = BibliometricCalculator.calculate_citation_impact
calculate_top_authors               = BibliometricCalculator.calculate_top_authors
calculate_top_journals              = BibliometricCalculator.calculate_top_journals
calculate_author_h_index            = BibliometricCalculator.calculate_author_h_index
calculate_citations_per_author      = BibliometricCalculator.calculate_citations_per_author
calculate_citation_distribution     = BibliometricCalculator.calculate_citation_distribution
calculate_yearly_citation_distribution = BibliometricCalculator.calculate_yearly_citation_distribution
generate_recommendations            = BibliometricCalculator.generate_recommendations
calculate_collaboration_index       = BibliometricCalculator.calculate_collaboration_index
calculate_bradford_zones            = BibliometricCalculator.calculate_bradford_zones
calculate_lotka_distribution        = BibliometricCalculator.calculate_lotka_distribution
calculate_journal_quartiles         = BibliometricCalculator.calculate_journal_quartiles
calculate_country_distribution      = BibliometricCalculator.calculate_country_distribution