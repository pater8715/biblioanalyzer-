"""
SJR Adapter - Infrastructure Layer

Adaptador para cargar y consultar datos del SCImago Journal Rank (SJR).
El archivo CSV se descarga gratuitamente desde scimagojr.com.

Regla hexagonal: este adaptador pertenece a infrastructure y
no debe ser importado directamente por el dominio.
"""
import re
import os
import pandas as pd
from functools import lru_cache
from typing import Optional, Dict


# Ruta por defecto del archivo SJR — ancla en la raíz del proyecto
# __file__ está en src/infrastructure/adapters/sjr_adapter.py
# subimos 3 niveles: adapters → infrastructure → src → raíz del proyecto
_PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)
_DEFAULT_SJR_PATH = os.path.join(_PROJECT_ROOT, "data", "sjr")


def _normalize_title(title: str) -> str:
    """Normaliza un título de revista para comparación robusta."""
    t = title.lower().strip()
    t = re.sub(r"[^a-z0-9\s]", "", t)   # elimina puntuación
    t = re.sub(r"\s+", " ", t).strip()
    return t


class SJRAdapter:
    """
    Carga el CSV de SCImago Journal Rank y expone consultas por
    título de revista o ISSN para obtener cuartil y métricas SJR.

    Estrategia de matching (en orden de prioridad):
      1. ISSN exacto (si el corpus lo proporciona)
      2. Título normalizado exacto
      3. Sin match → cuartil desconocido
    """

    def __init__(self, sjr_dir: str = _DEFAULT_SJR_PATH):
        self._df: Optional[pd.DataFrame] = None
        self._by_title:  Dict[str, dict] = {}
        self._by_issn:   Dict[str, dict] = {}
        self._sjr_dir = sjr_dir
        self._load()

    def _load(self) -> None:
        """Carga el CSV SJR más reciente disponible en sjr_dir."""
        if not os.path.isdir(self._sjr_dir):
            return

        csv_files = sorted(
            [f for f in os.listdir(self._sjr_dir) if f.endswith(".csv")],
            reverse=True,   # el más reciente primero
        )
        if not csv_files:
            return

        path = os.path.join(self._sjr_dir, csv_files[0])
        try:
            df = pd.read_csv(path, sep=";", dtype=str)
        except Exception:
            return

        # Normalizar columna de cuartil
        df["SJR Best Quartile"] = df["SJR Best Quartile"].fillna("-").str.strip()
        df["Title"] = df["Title"].fillna("").str.strip()
        df["Issn"] = df["Issn"].fillna("").str.strip()

        # Convertir SJR a float (usa coma como decimal)
        df["SJR_float"] = (
            df["SJR"].str.replace(",", ".").str.strip()
            .apply(lambda x: float(x) if x else 0.0)
        )

        self._df = df

        # Índice por título normalizado
        for _, row in df.iterrows():
            key = _normalize_title(row["Title"])
            if key:
                self._by_title[key] = self._row_to_dict(row)

            # Índice por cada ISSN (puede haber varios separados por ", ")
            for issn in row["Issn"].replace("-", "").split(","):
                issn_clean = issn.strip().replace("-", "")
                if issn_clean:
                    self._by_issn[issn_clean] = self._row_to_dict(row)

    @staticmethod
    def _row_to_dict(row: pd.Series) -> dict:
        return {
            "title":     row.get("Title", ""),
            "quartile":  row.get("SJR Best Quartile", "-"),
            "sjr":       row.get("SJR_float", 0.0),
            "h_index":   row.get("H index", ""),
            "categories": row.get("Categories", ""),
        }

    def is_loaded(self) -> bool:
        return self._df is not None and len(self._by_title) > 0

    def lookup_by_title(self, journal_title: str) -> Optional[dict]:
        """Busca una revista por título normalizado."""
        key = _normalize_title(journal_title)
        return self._by_title.get(key)

    def lookup_by_issn(self, issn: str) -> Optional[dict]:
        """Busca una revista por ISSN (sin guiones)."""
        clean = issn.replace("-", "").strip()
        return self._by_issn.get(clean)

    def lookup(self, journal_title: str, issn: str = "") -> Optional[dict]:
        """Intenta ISSN primero, luego título normalizado."""
        if issn:
            result = self.lookup_by_issn(issn)
            if result:
                return result
        return self.lookup_by_title(journal_title)

    def total_journals(self) -> int:
        return len(self._by_title)


# Singleton — cargado una sola vez por proceso
@lru_cache(maxsize=1)
def get_sjr_adapter() -> SJRAdapter:
    return SJRAdapter()
