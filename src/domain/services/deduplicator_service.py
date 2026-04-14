"""
Deduplicator Service - Domain Layer

Servicio de dominio para detección y eliminación de duplicados bibliográficos.

Regla hexagonal: Este servicio pertenece al dominio y no debe
importar nada de infrastructure.
"""
import pandas as pd
import numpy as np
from typing import Set
from thefuzz import fuzz

# Stopwords a ignorar al calcular el bloque de bloqueo fuzzy.
# Incluye artículos y preposiciones comunes en inglés y español.
_STOP_BLOCK: Set[str] = {
    'a', 'an', 'the', 'of', 'in', 'on', 'for', 'and', 'or', 'to',
    'with', 'at', 'by', 'from', 'is', 'are', 'was', 'were',
    'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas',
    'de', 'del', 'en', 'con', 'por', 'para', 'y', 'o', 'e',
}


class DeduplicatorService:
    """
    Servicio de deduplicación de documentos bibliográficos.

    Implementa deduplicación multinivel:
    1. Por DOI exacto normalizado
    2. Por combinación Título + Revista + Año
    3. Por similitud difusa de título (TheFuzz)
    """

    @staticmethod
    def detect_duplicates(df: pd.DataFrame, fuzzy_threshold: int = 90) -> pd.DataFrame:
        """
        Deduplicador multinivel:
          1. Por DOI exacto normalizado
          2. Por combinación Título + Revista + Año (exacto normalizado)
          3. Por similitud difusa de título (TheFuzz ratio > threshold)
        Conserva el registro con más citaciones en cada grupo duplicado.
        """
        if df.empty:
            return df

        # Nivel 1: Duplicados exactos por DOI
        if 'doi_norm' in df.columns:
            df['doi_norm'] = df['doi_norm'].replace('', np.nan)
            mask_doi = df['doi_norm'].notna()
            df_with_doi = df[mask_doi].sort_values('citations', ascending=False).drop_duplicates(
                subset=['doi_norm'], keep='first'
            )
            df_without_doi = df[~mask_doi]
            df = pd.concat([df_with_doi, df_without_doi], ignore_index=True)

        # Nivel 2: Duplicados por Título + Revista + Año
        combo_cols = []
        if 'title_norm' in df.columns:
            combo_cols.append('title_norm')
        if 'journal' in df.columns:
            combo_cols.append('journal')
        if 'year' in df.columns:
            combo_cols.append('year')

        if len(combo_cols) >= 2:
            df = df.sort_values('citations', ascending=False).drop_duplicates(
                subset=combo_cols, keep='first'
            ).reset_index(drop=True)

        # Nivel 3: Similitud difusa de títulos
        if 'title_norm' in df.columns and len(df) <= 5000:
            df = DeduplicatorService._fuzzy_dedup_titles(df, threshold=fuzzy_threshold)

        # Limpiar columnas auxiliares
        cols_to_drop = [c for c in ['title_norm', 'doi_norm', 'authors_norm', 'keywords_norm'] if c in df.columns]
        df = df.drop(columns=cols_to_drop, errors='ignore')

        return df.reset_index(drop=True)

    @staticmethod
    def _fuzzy_dedup_titles(df: pd.DataFrame, threshold: int = 90) -> pd.DataFrame:
        """
        Deduplicación difusa: compara títulos normalizados con TheFuzz.
        Marca para eliminación los duplicados con ratio >= threshold.
        """
        if 'title_norm' not in df.columns or df.empty:
            return df

        titles = df['title_norm'].fillna('').tolist()
        n = len(titles)
        to_remove: Set[int] = set()

        # Estrategia de bloques: agrupar por primera palabra significativa
        # (excluyendo artículos y stopwords iniciales para evitar falsos negativos).
        def _block_key(title: str) -> str:
            tokens = title.split()
            significant = [t for t in tokens if t not in _STOP_BLOCK and len(t) > 2]
            anchor = significant[0] if significant else (tokens[0] if tokens else title)
            return anchor[:6]

        blocks = {}
        for idx, title in enumerate(titles):
            if idx in to_remove or len(title) < 6:
                continue
            key = _block_key(title)
            if key not in blocks:
                blocks[key] = []
            blocks[key].append(idx)

        for block_key, indices in blocks.items():
            if len(indices) < 2:
                continue
            for i in range(len(indices)):
                if indices[i] in to_remove:
                    continue
                for j in range(i + 1, len(indices)):
                    if indices[j] in to_remove:
                        continue
                    ratio = fuzz.ratio(titles[indices[i]], titles[indices[j]])
                    if ratio >= threshold:
                        # Conservar el que tenga más citaciones
                        cites_i = df.iloc[indices[i]].get('citations', 0) or 0
                        cites_j = df.iloc[indices[j]].get('citations', 0) or 0
                        if cites_i >= cites_j:
                            to_remove.add(indices[j])
                        else:
                            to_remove.add(indices[i])

        if to_remove:
            df = df.drop(index=list(to_remove))

        return df


# Función de compatibilidad para imports existentes
detect_duplicates = DeduplicatorService.detect_duplicates