"""
Normalizer Service - Domain Layer

Servicio de dominio para normalización de texto y metadatos bibliográficos.

Regla hexagonal: Este servicio pertenece al dominio y no debe
importar nada de infrastructure.
"""
import re
import pandas as pd
from typing import List, Union

# Intentar importar NLTK para lemmatización avanzada
try:
    from nltk.stem import WordNetLemmatizer
    from nltk.corpus import stopwords
    import nltk
    try:
        nltk.data.find('corpora/wordnet')
    except LookupError:
        nltk.download('wordnet', quiet=True)
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)

    _lemmatizer = WordNetLemmatizer()
    _stopwords_en = set(stopwords.words('english'))
    _stopwords_es = set(stopwords.words('spanish')) if 'spanish' in stopwords.fileids() else set()
    _all_stopwords = _stopwords_en | _stopwords_es
    HAS_NLTK = True
except ImportError:
    HAS_NLTK = False
    _lemmatizer = None
    _all_stopwords = set()


class TextNormalizer:
    """
    Normalizador de texto para metadatos bibliográficos.

    Servicio de dominio que encapsula la lógica de normalización
    de títulos, autores, keywords y otros campos.
    """

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalización básica: minúsculas, sin puntuación, espacios colapsados."""
        if not isinstance(text, str):
            return ""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text

    @staticmethod
    def normalize_author_name(author: str) -> str:
        """
        Estandariza un nombre de autor con heurísticas de desambiguación.
        """
        if not isinstance(author, str) or not author.strip():
            return ""

        name = author.lower().strip()

        # Eliminar sufijos académicos comunes
        suffixes = r'\b(jr\.?|sr\.?|ii|iii|iv|ph\.?d\.?|m\.?d\.?|m\.?sc\.?|dr\.?)\b'
        name = re.sub(suffixes, '', name)

        # Si tiene formato "Apellido, Nombre" → "apellido nombre"
        if ',' in name:
            parts = [p.strip() for p in name.split(',', 1)]
            name = f"{parts[0]} {parts[1]}" if len(parts) == 2 else parts[0]

        # Normalizar puntos en iniciales
        name = re.sub(r'\.', '', name)

        # Limpiar caracteres especiales y colapsar espacios
        name = re.sub(r'[^\w\s]', '', name)
        name = re.sub(r'\s+', ' ', name).strip()

        return name

    @staticmethod
    def lemmatize_keyword(keyword: str) -> str:
        """
        Lemmatiza una palabra clave: elimina stopwords y aplica
        WordNet lemmatizer de NLTK si está disponible.
        """
        if not isinstance(keyword, str) or not keyword.strip():
            return ""

        kw = keyword.lower().strip()

        if HAS_NLTK and _lemmatizer:
            tokens = kw.split()
            lemmatized = [
                _lemmatizer.lemmatize(t)
                for t in tokens
                if t not in _all_stopwords and len(t) > 1
            ]
            return ' '.join(lemmatized) if lemmatized else kw
        else:
            return TextNormalizer.normalize_text(kw)

    @staticmethod
    def normalize_list_of_strings(items: Union[List[str], str]) -> List[str]:
        """Normaliza una lista de strings."""
        if isinstance(items, str):
            if items.startswith('[') and items.endswith(']'):
                try:
                    import json
                    items = json.loads(items)
                except Exception:
                    items = []
            else:
                items = [items]
        if not isinstance(items, list):
            return []

        return [TextNormalizer.normalize_text(i) for i in items if i]

    @staticmethod
    def normalize_authors_list(items: Union[List[str], str]) -> List[str]:
        """Normaliza una lista de autores con desambiguación heurística."""
        if isinstance(items, str):
            if items.startswith('[') and items.endswith(']'):
                try:
                    import json
                    items = json.loads(items)
                except Exception:
                    items = []
            else:
                items = [items]
        if not isinstance(items, list):
            return []

        return [TextNormalizer.normalize_author_name(a) for a in items if a and str(a).strip()]

    @staticmethod
    def normalize_keywords_list(items: Union[List[str], str]) -> List[str]:
        """Normaliza una lista de keywords con lemmatización."""
        if isinstance(items, str):
            if items.startswith('[') and items.endswith(']'):
                try:
                    import json
                    items = json.loads(items)
                except Exception:
                    items = []
            else:
                items = [items]
        if not isinstance(items, list):
            return []

        return [TextNormalizer.lemmatize_keyword(k) for k in items if k and str(k).strip()]

    @staticmethod
    def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza el DataFrame completo aplicando:
        - Normalización de títulos
        - Normalización de DOIs
        - Desambiguación de autores
        - Lemmatización de keywords
        """
        df = df.copy()

        if 'title' in df.columns:
            df['title_norm'] = df['title'].apply(TextNormalizer.normalize_text)

        if 'doi' in df.columns:
            df['doi_norm'] = df['doi'].apply(lambda x: str(x).lower().strip() if pd.notna(x) else None)

        if 'authors' in df.columns:
            df['authors_norm'] = df['authors'].apply(TextNormalizer.normalize_authors_list)

        if 'keywords' in df.columns:
            df['keywords_norm'] = df['keywords'].apply(TextNormalizer.normalize_keywords_list)

        return df


# Funciones de compatibilidad para imports existentes
normalize_text = TextNormalizer.normalize_text
normalize_author_name = TextNormalizer.normalize_author_name
lemmatize_keyword = TextNormalizer.lemmatize_keyword
normalize_list_of_strings = TextNormalizer.normalize_list_of_strings
normalize_authors_list = TextNormalizer.normalize_authors_list
normalize_keywords_list = TextNormalizer.normalize_keywords_list
normalize_dataframe = TextNormalizer.normalize_dataframe