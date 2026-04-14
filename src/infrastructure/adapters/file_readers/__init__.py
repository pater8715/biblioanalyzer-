"""
File Readers - Infrastructure Adapters

Adaptadores para lectura de diferentes formatos de archivo bibliográfico.
Implementan el patrón Adapter para la capa de dominio.

Regla hexagonal: Estos adaptadores están en infrastructure y
convierten datos externos al formato que espera el dominio.
"""
import pandas as pd
import io
import rispy
import bibtexparser
from typing import Dict, List, Any, Optional


class FileReaderAdapter:
    """
    Adaptador para lectura de archivos bibliográficos.

    Soporta múltiples formatos: CSV, RIS, BibTeX.
    Convierte los datos al formato estándar esperado por el dominio.
    """

    # Sinónimos de columnas por campo canónico
    COLUMN_SYNONYMS: Dict[str, List[str]] = {
        'title': ['title', 'article title', 'document title', 'paper title', 'título', 'titulo'],
        'abstract': ['abstract', 'resumen', 'author abstract'],
        'authors': ['authors', 'author', 'author(s)', 'authors/editors', 'au'],
        'year': ['year', 'publication year', 'year published', 'pub year', 'py', 'año'],
        'journal': ['source title', 'journal', 'publication name', 'source', 'journal name',
                    'journal/book', 'so', 'revista'],
        'doi': ['doi', 'article doi'],
        'url': ['url', 'link', 'accession number'],
        'citations': ['cited by', 'times cited', 'cite score', 'citation count',
                      'times cited, all databases', 'tc', 'cites'],
        'keywords_author': ['author keywords', 'de', 'palabras clave'],
        'keywords_index':  ['index keywords', 'id', 'keywords plus'],
        'keywords':        ['keywords'],   # campo genérico de fallback
        'institution': ['affiliations', 'affiliation', 'institution', 'organizations'],
        'country': ['country', 'countries'],
        # Referencias citadas: Scopus → "References", WoS → "Cited References"
        'references': ['references', 'cited references', 'cr'],
    }

    @staticmethod
    def _auto_map_columns(df: pd.DataFrame) -> pd.DataFrame:
        """Mapeo automático de columnas case-insensitive con sinónimos."""
        col_lower = {c.lower().strip(): c for c in df.columns}
        rename_map = {}

        for canonical, synonyms in FileReaderAdapter.COLUMN_SYNONYMS.items():
            for syn in synonyms:
                if syn in col_lower and canonical not in df.columns:
                    rename_map[col_lower[syn]] = canonical
                    break

        return df.rename(columns=rename_map)

    @staticmethod
    def read_csv(file_content: bytes) -> pd.DataFrame:
        """Lee un archivo CSV con múltiples codificaciones y separadores."""
        df = None

        for enc in ('utf-8-sig', 'utf-8', 'latin1'):
            for sep in (',', ';', '\t'):
                try:
                    df = pd.read_csv(
                        io.BytesIO(file_content), encoding=enc, sep=sep,
                        on_bad_lines='skip', low_memory=False
                    )
                    if len(df.columns) > 2:
                        break
                except Exception:
                    continue
            if df is not None and len(df.columns) > 2:
                break

        if df is None or df.empty:
            return pd.DataFrame()

        # Mapeo automático de columnas
        df = FileReaderAdapter._auto_map_columns(df)

        # Convertir año a entero
        if 'year' in df.columns:
            df['year'] = pd.to_numeric(df['year'], errors='coerce').fillna(0).astype(int)

        # Parsear listas
        if 'authors' in df.columns:
            df['authors'] = df['authors'].apply(
                lambda x: [a.strip() for a in str(x).split(';') if a.strip()] if pd.notna(x) else []
            )

        for kw_col in ('keywords_author', 'keywords_index', 'keywords'):
            if kw_col in df.columns:
                df[kw_col] = df[kw_col].apply(
                    lambda x: [k.strip() for k in str(x).split(';') if k.strip()] if pd.notna(x) else []
                )

        # keywords combinadas: author + index (evita duplicados)
        if 'keywords_author' in df.columns or 'keywords_index' in df.columns:
            def _combine(row):
                a = row.get('keywords_author', []) or []
                b = row.get('keywords_index', []) or []
                seen = set()
                combined = []
                for kw in list(a) + list(b):
                    kl = kw.lower()
                    if kl not in seen:
                        seen.add(kl)
                        combined.append(kw)
                return combined
            df['keywords'] = df.apply(_combine, axis=1)

        # Referencias citadas: split por "; " o "\n"
        if 'references' in df.columns:
            df['references'] = df['references'].apply(
                lambda x: [r.strip() for r in str(x).replace('\n', ';').split(';') if r.strip()] if pd.notna(x) else []
            )

        df['source'] = 'csv'
        return df

    @staticmethod
    def read_ris(file_content: bytes) -> pd.DataFrame:
        """Lee un archivo RIS."""
        text = file_content.decode('utf-8')
        entries = rispy.loads(text)
        data = []

        for en in entries:
            # rispy mapea CR (cited references WoS) → 'referenced_by' o 'unknown_tag'
            refs = (
                en.get('cited_references', [])
                or en.get('references', [])
                or en.get('referenced_by', [])
                or en.get('unknown_tag', {}).get('CR', [])
            )
            if isinstance(refs, str):
                refs = [r.strip() for r in refs.split(';') if r.strip()]
            data.append({
                'title':      en.get('title', ''),
                'abstract':   en.get('abstract', ''),
                'authors':    en.get('authors', []),
                'year':       int(en.get('year', 0)) if en.get('year') else 0,
                'journal':    en.get('journal_name', ''),
                'doi':        en.get('doi', ''),
                'url':        en.get('url', ''),
                'keywords':   en.get('keywords', []),
                'references': refs if isinstance(refs, list) else [],
                'source':     'ris',
            })

        return pd.DataFrame(data)

    @staticmethod
    def read_bibtex(file_content: bytes) -> pd.DataFrame:
        """Lee un archivo BibTeX."""
        text = file_content.decode('utf-8')
        bib_database = bibtexparser.loads(text)
        data = []

        for en in bib_database.entries:
            authors = en.get('author', '').split(' and ')
            data.append({
                'id': en.get('ID', ''),
                'title': en.get('title', '').replace('{', '').replace('}', ''),
                'abstract': en.get('abstract', ''),
                'authors': authors if en.get('author') else [],
                'year': int(en.get('year', 0)) if en.get('year') else 0,
                'journal': en.get('journal', ''),
                'doi': en.get('doi', ''),
                'url': en.get('url', ''),
                'keywords': [k.strip() for k in en.get('keywords', '').split(',')] if en.get('keywords') else [],
                'source': 'bibtex'
            })

        return pd.DataFrame(data)

    @staticmethod
    def read_file(file_content: bytes, file_extension: str) -> pd.DataFrame:
        """
        Lee un archivo según su extensión.

        Args:
            file_content: Contenido del archivo en bytes
            file_extension: Extensión del archivo (csv, ris, bib)

        Returns:
            DataFrame con los documentos leídos
        """
        ext = file_extension.lower().strip('.')

        if ext == 'csv':
            return FileReaderAdapter.read_csv(file_content)
        elif ext == 'ris':
            return FileReaderAdapter.read_ris(file_content)
        elif ext in ('bib', 'bibtex'):
            return FileReaderAdapter.read_bibtex(file_content)
        else:
            raise ValueError(f"Formato de archivo no soportado: {ext}")


# Funciones de compatibilidad
read_csv = FileReaderAdapter.read_csv
read_ris = FileReaderAdapter.read_ris
read_bib = FileReaderAdapter.read_bibtex
read_file = FileReaderAdapter.read_file