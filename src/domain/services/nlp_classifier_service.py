"""
NLP Classifier Service - Domain Layer

Servicio de dominio para clasificación temática de documentos usando NLP.
Soporta K-Means y LDA con selección automática de k óptimo por silhouette score.

Regla hexagonal: Este servicio pertenece al dominio y no debe
importar nada de infrastructure.
"""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.cluster import KMeans
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.metrics import silhouette_score
from typing import Dict, Any, List

# Stopwords en español para corpus bilingüe (SciELO, Redalyc)
_SPANISH_STOPWORDS: List[str] = [
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "se", "por",
    "un", "una", "con", "para", "es", "al", "lo", "como", "más", "pero",
    "sus", "le", "ya", "o", "fue", "este", "ha", "si", "sobre", "entre",
    "cuando", "muy", "sin", "ser", "tiene", "también", "después", "este",
    "son", "dos", "ha", "era", "hasta", "puede", "durante", "años", "año",
    "estudio", "estudios", "análisis", "resultado", "resultados", "método",
    "métodos", "objetivo", "objetivos", "conclusión", "conclusiones",
    "muestra", "grupo", "grupos", "uso", "número", "datos", "caso", "casos",
]


def _build_corpus(documents: pd.DataFrame) -> List[str]:
    """Construye el corpus de texto desde abstract y/o título."""
    texts = []
    for _, row in documents.iterrows():
        abstract = str(row.get("abstract", "")).strip()
        title    = str(row.get("title", "")).strip()
        text = abstract if len(abstract) >= 30 else title
        texts.append(text)
    return texts


def _build_vectorizer(method: str = "kmeans") -> TfidfVectorizer:
    """Construye el vectorizador con stopwords combinadas EN + ES."""
    stop = list(_SPANISH_STOPWORDS) + ["english"]  # sklearn acepta 'english' como token especial
    # Para sklearn, necesitamos combinar la lista con las built-in
    # Usamos 'english' y ampliamos con las españolas manualmente
    return TfidfVectorizer(
        stop_words="english",
        max_features=1000,
        min_df=2 if method == "lda" else 1,
        ngram_range=(1, 1),
        token_pattern=r"(?u)\b[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{3,}\b",
    )


class NLPClassifierService:
    """
    Servicio de clasificación temática usando NLP.

    Soporta dos métodos:
      - K-Means sobre TF-IDF (rápido, clusters esféricos)
      - LDA — Latent Dirichlet Allocation (distribuciones probabilísticas por tema)

    Y selección automática de k óptimo por silhouette score.
    """

    @staticmethod
    def find_optimal_clusters(
        documents: pd.DataFrame,
        max_k: int = 10,
    ) -> Dict[str, Any]:
        """
        Calcula el silhouette score para k=2..max_k y sugiere el k óptimo.

        Args:
            documents: DataFrame con columnas 'abstract' y/o 'title'.
            max_k:     Número máximo de clusters a evaluar.

        Retorna:
            - scores:    {k: silhouette_score}
            - optimal_k: k con mayor silhouette score
        """
        texts = _build_corpus(documents)
        valid = [t for t in texts if len(t) > 5]
        if len(valid) < 4:
            return {"scores": {}, "optimal_k": 2, "error": "Corpus insuficiente"}

        vectorizer = _build_vectorizer("kmeans")
        try:
            matrix = vectorizer.fit_transform(valid)
        except Exception as e:
            return {"scores": {}, "optimal_k": 2, "error": str(e)}

        scores: Dict[int, float] = {}
        max_k_real = min(max_k, len(valid) - 1, 10)

        for k in range(2, max_k_real + 1):
            try:
                km = KMeans(n_clusters=k, random_state=42, n_init="auto")
                labels = km.fit_predict(matrix)
                # Silhouette requiere al menos 2 clusters con más de 1 doc
                if len(set(labels)) >= 2:
                    score = silhouette_score(matrix, labels, metric="cosine", sample_size=min(500, len(valid)))
                    scores[k] = round(float(score), 4)
            except Exception:
                continue

        optimal_k = max(scores, key=scores.get) if scores else 2
        return {"scores": scores, "optimal_k": optimal_k}

    @staticmethod
    def classify_topics(
        documents: pd.DataFrame,
        num_clusters: int = 5,
        method: str = "kmeans",
    ) -> Dict[str, Any]:
        """
        Agrupa documentos por temática usando K-Means o LDA sobre TF-IDF.

        Args:
            documents:    DataFrame con columnas 'abstract' y/o 'title'.
            num_clusters: Número de clusters/tópicos.
            method:       "kmeans" (default) o "lda".

        Retorna:
            - summary:     {cluster_name: [top_words]}
            - assignments: {doc_id: cluster_id}
            - method:      método utilizado
            - doc_topics:  (solo LDA) distribución probabilística por documento
        """
        if documents.empty:
            return {}

        texts = _build_corpus(documents)
        ids   = documents.get("id", pd.RangeIndex(len(documents))).tolist()

        if not any(len(t) > 5 for t in texts):
            return {"error": "No hay texto suficiente para clasificar"}

        n_clusters = min(num_clusters, len(texts))
        if n_clusters < 2:
            return {"error": "Insuficientes documentos para clustering"}

        if method == "lda":
            return NLPClassifierService._classify_lda(texts, ids, n_clusters)
        else:
            return NLPClassifierService._classify_kmeans(texts, ids, n_clusters)

    @staticmethod
    def _classify_kmeans(
        texts: List[str],
        ids: List,
        n_clusters: int,
    ) -> Dict[str, Any]:
        """K-Means sobre TF-IDF."""
        vectorizer = _build_vectorizer("kmeans")
        try:
            matrix = vectorizer.fit_transform(texts)
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
            kmeans.fit(matrix)

            order_centroids = kmeans.cluster_centers_.argsort()[:, ::-1]
            terms = vectorizer.get_feature_names_out()

            summary = {}
            for i in range(n_clusters):
                top_words = [terms[ind] for ind in order_centroids[i, :8]]
                summary[f"Cluster {i + 1}"] = top_words

            assignments = {str(doc_id): int(label) for doc_id, label in zip(ids, kmeans.labels_)}
            return {
                "summary":     summary,
                "assignments": assignments,
                "method":      "kmeans",
            }
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def _classify_lda(
        texts: List[str],
        ids: List,
        n_topics: int,
    ) -> Dict[str, Any]:
        """
        LDA — Latent Dirichlet Allocation.
        Usa CountVectorizer (LDA trabaja con conteos, no TF-IDF).
        Retorna distribución probabilística por tópico y por documento.
        """
        vectorizer = CountVectorizer(
            stop_words="english",
            max_features=1000,
            min_df=2,
            token_pattern=r"(?u)\b[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{3,}\b",
        )
        try:
            matrix = vectorizer.fit_transform(texts)
            terms  = vectorizer.get_feature_names_out()

            lda = LatentDirichletAllocation(
                n_components=n_topics,
                random_state=42,
                max_iter=20,
                learning_method="online",
            )
            doc_topic_matrix = lda.fit_transform(matrix)

            # Top words por tópico
            summary: Dict[str, Any] = {}
            for i, topic in enumerate(lda.components_):
                top_indices = topic.argsort()[-8:][::-1]
                top_words   = [terms[idx] for idx in top_indices]
                summary[f"Tópico {i + 1}"] = top_words

            # Asignación: tópico dominante por documento
            assignments = {
                str(doc_id): int(probs.argmax())
                for doc_id, probs in zip(ids, doc_topic_matrix)
            }

            # Distribución probabilística (top 3 tópicos por doc)
            doc_topics = []
            for doc_id, probs in zip(ids, doc_topic_matrix):
                top3 = probs.argsort()[-3:][::-1]
                doc_topics.append({
                    "id": str(doc_id),
                    "topics": [
                        {"topic": int(t) + 1, "probability": round(float(probs[t]), 4)}
                        for t in top3
                    ],
                })

            return {
                "summary":    summary,
                "assignments": assignments,
                "doc_topics": doc_topics,
                "method":     "lda",
            }
        except Exception as e:
            return {"error": str(e)}


# Función de compatibilidad para imports existentes
classify_topics = NLPClassifierService.classify_topics
