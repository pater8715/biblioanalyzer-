"""
Network Service - Domain Layer

Servicio de dominio para construcción de redes bibliométricas.
Usa NetworkX para análisis de grafos.

Regla hexagonal: Este servicio pertenece al dominio y no debe
importar nada de infrastructure.
"""
import networkx as nx
import pandas as pd
import numpy as np
from itertools import combinations
from collections import defaultdict
from typing import Dict, Any, List, Tuple


class NetworkBuilder:
    """
    Constructor de redes bibliométricas.

    Servicio de dominio que encapsula la lógica de construcción
    de grafos de co-autoría, co-palabras y co-papers.
    """

    @staticmethod
    def create_coauthorship_network(documents: pd.DataFrame, min_edges: int = 1) -> nx.Graph:
        """
        Construye un grafo de co-autoría ponderado.
        Calcula además un atributo de correlación (Jaccard) sobre cada arista.
        """
        G = nx.Graph()
        if 'authors' not in documents.columns or documents.empty:
            return G

        author_paper_count: Dict[str, int] = defaultdict(int)

        for _, row in documents.iterrows():
            authors_list = row.get('authors', [])
            if not isinstance(authors_list, list):
                continue
            valid_authors = [str(a).strip() for a in authors_list if a and len(str(a).strip()) > 0]

            for author in valid_authors:
                author_paper_count[author] += 1

            for author in valid_authors:
                if G.has_node(author):
                    G.nodes[author]['weight'] = G.nodes[author].get('weight', 0) + 1
                else:
                    G.add_node(author, weight=1)

            for u, v in combinations(valid_authors, 2):
                if G.has_edge(u, v):
                    G[u][v]['weight'] += 1
                else:
                    G.add_edge(u, v, weight=1)

        for u, v, data in G.edges(data=True):
            co_papers = data['weight']
            papers_u = author_paper_count.get(u, 1)
            papers_v = author_paper_count.get(v, 1)

            jaccard = co_papers / (papers_u + papers_v - co_papers) if (papers_u + papers_v - co_papers) > 0 else 0.0
            data['jaccard'] = round(jaccard, 4)

            assoc_strength = co_papers / (papers_u * papers_v) if (papers_u * papers_v) > 0 else 0.0
            data['association_strength'] = round(assoc_strength, 4)

        if min_edges > 1:
            edges_to_remove = [(u, v) for u, v, d in G.edges(data=True) if d['weight'] < min_edges]
            G.remove_edges_from(edges_to_remove)
            nodes_to_remove = [node for node, degree in dict(G.degree()).items() if degree == 0]
            G.remove_nodes_from(nodes_to_remove)

        return G

    @staticmethod
    def create_keyword_network(
        documents: pd.DataFrame,
        min_edges: int = 2,
        max_keywords_per_doc: int = 15,
        keyword_type: str = "all",
    ) -> nx.Graph:
        """
        Construye un grafo de co-ocurrencia de palabras clave.

        Args:
            keyword_type: "all"    → keywords combinadas (author + index)
                          "author" → solo Author Keywords
                          "index"  → solo Index Keywords / Keywords Plus

        Atributos de nodo:
          - weight: número de documentos en que aparece la keyword
          - cluster: comunidad detectada por greedy_modularity_communities

        Atributos de arista:
          - weight: co-ocurrencias brutas
          - association_strength: weight / (freq_u * freq_v)  — normalización bibliométrica
        """
        G = nx.Graph()

        # Seleccionar columna de keywords según tipo
        if keyword_type == "author" and "keywords_author" in documents.columns:
            kw_col = "keywords_author"
        elif keyword_type == "index" and "keywords_index" in documents.columns:
            kw_col = "keywords_index"
        else:
            kw_col = "keywords"

        if kw_col not in documents.columns or documents.empty:
            return G

        for _, row in documents.iterrows():
            kw_list = row.get(kw_col, [])
            if not isinstance(kw_list, list):
                continue
            valid_kw = [str(k).strip().lower() for k in kw_list if k and len(str(k).strip()) > 1][:max_keywords_per_doc]

            for kw in valid_kw:
                if G.has_node(kw):
                    G.nodes[kw]['weight'] = G.nodes[kw].get('weight', 0) + 1
                else:
                    G.add_node(kw, weight=1)

            for u, v in combinations(set(valid_kw), 2):
                if G.has_edge(u, v):
                    G[u][v]['weight'] += 1
                else:
                    G.add_edge(u, v, weight=1)

        if min_edges > 1:
            edges_to_remove = [(u, v) for u, v, d in G.edges(data=True) if d['weight'] < min_edges]
            G.remove_edges_from(edges_to_remove)
            nodes_to_remove = [n for n, deg in dict(G.degree()).items() if deg == 0]
            G.remove_nodes_from(nodes_to_remove)

        # Association strength: normaliza co-ocurrencias por frecuencia individual
        for u, v, data in G.edges(data=True):
            freq_u = G.nodes[u].get('weight', 1)
            freq_v = G.nodes[v].get('weight', 1)
            denom = freq_u * freq_v
            data['association_strength'] = round(data['weight'] / denom, 6) if denom > 0 else 0.0

        # Detección de comunidades temáticas
        if G.number_of_nodes() > 0:
            try:
                from networkx.algorithms.community import greedy_modularity_communities
                communities = greedy_modularity_communities(G, weight='weight')
                for cluster_id, community in enumerate(communities):
                    for node in community:
                        G.nodes[node]['cluster'] = cluster_id
            except Exception:
                for node in G.nodes():
                    G.nodes[node]['cluster'] = 0

        return G

    @staticmethod
    def create_copapers_network(documents: pd.DataFrame, min_shared_authors: int = 1) -> nx.Graph:
        """
        Crea un grafo donde los nodos son documentos y se conectan
        si comparten al menos `min_shared_authors` autores.
        """
        G = nx.Graph()
        if 'authors' not in documents.columns or documents.empty:
            return G

        author_to_docs: Dict[str, set] = defaultdict(set)
        doc_titles: Dict[int, str] = {}

        for idx, row in documents.iterrows():
            doc_id = idx
            title = str(row.get('title', f'Doc_{idx}'))[:80]
            doc_titles[doc_id] = title
            authors = row.get('authors', [])
            if isinstance(authors, list):
                for a in authors:
                    a_clean = str(a).strip()
                    if a_clean:
                        author_to_docs[a_clean].add(doc_id)

        doc_pair_count: Dict[Tuple[int, int], int] = defaultdict(int)
        for author, doc_ids in author_to_docs.items():
            if len(doc_ids) < 2:
                continue
            for d1, d2 in combinations(sorted(doc_ids), 2):
                doc_pair_count[(d1, d2)] += 1

        for (d1, d2), shared in doc_pair_count.items():
            if shared >= min_shared_authors:
                t1 = doc_titles.get(d1, f'Doc_{d1}')
                t2 = doc_titles.get(d2, f'Doc_{d2}')
                if not G.has_node(t1):
                    G.add_node(t1, doc_id=d1)
                if not G.has_node(t2):
                    G.add_node(t2, doc_id=d2)
                G.add_edge(t1, t2, weight=shared)

        return G

    @staticmethod
    def network_to_dict(G: nx.Graph) -> dict:
        """Convierte un grafo NetworkX a un diccionario serializable JSON."""
        from networkx.readwrite import json_graph
        return json_graph.node_link_data(G)

    @staticmethod
    def get_network_stats(G: nx.Graph) -> dict:
        """Devuelve estadísticas clave de un grafo."""
        if G.number_of_nodes() == 0:
            return {"nodes": 0, "edges": 0, "density": 0.0, "components": 0}
        return {
            "nodes": G.number_of_nodes(),
            "edges": G.number_of_edges(),
            "density": round(nx.density(G), 6),
            "components": nx.number_connected_components(G),
        }

    @staticmethod
    def calculate_thematic_map(G: nx.Graph) -> List[Dict[str, Any]]:
        """
        Calcula el Mapa Temático (Cobo et al., 2011) sobre una red de keywords
        con clusters ya asignados (atributo 'cluster' en nodos).

        Para cada cluster calcula:
          - density:    cohesión interna = sum(internal_weights) / n*(n-1)/2
                        (normalizada por el máximo de aristas posibles dentro del cluster)
          - centrality: relevancia externa = sum(external_weights) al resto de la red

        Cuadrantes (umbral = mediana de cada dimensión):
          - Motor themes     (alta centralidad, alta densidad): temas maduros y dominantes
          - Niche themes     (baja centralidad, alta densidad): temas especializados/periféricos
          - Emerging themes  (alta centralidad, baja densidad): temas en consolidación
          - Basic themes     (baja centralidad, baja densidad): temas marginales

        Retorna lista de dicts con info de cada cluster ordenados por centralidad desc.
        """
        if G.number_of_nodes() == 0:
            return []

        # Agrupar nodos por cluster
        clusters: Dict[int, List[str]] = defaultdict(list)
        for node, data in G.nodes(data=True):
            cid = data.get("cluster", 0)
            clusters[cid].append(node)

        if len(clusters) < 2:
            return []

        cluster_stats = []
        for cid, members in clusters.items():
            member_set = set(members)
            n = len(members)

            # Aristas internas (ambos extremos en el cluster)
            internal_w = 0.0
            external_w = 0.0
            top_words = sorted(
                members,
                key=lambda nd: G.nodes[nd].get("weight", 0),
                reverse=True,
            )[:6]

            for u, v, edata in G.edges(members, data=True):
                w = edata.get("weight", 1)
                if u in member_set and v in member_set:
                    internal_w += w
                else:
                    external_w += w

            # Density: normalizar por pares posibles dentro del cluster
            max_internal = n * (n - 1) / 2 if n > 1 else 1
            density = round(internal_w / max_internal, 6) if max_internal > 0 else 0.0

            cluster_stats.append({
                "cluster":     cid + 1,           # 1-indexed para display
                "size":        n,
                "density":     density,
                "centrality":  round(external_w, 4),
                "top_words":   top_words,
            })

        if not cluster_stats:
            return []

        # Cuadrante: umbral = mediana de cada dimensión
        median_density     = float(np.median([c["density"]     for c in cluster_stats]))
        median_centrality  = float(np.median([c["centrality"]  for c in cluster_stats]))

        quadrant_map = {
            (True,  True):  "Motor themes",
            (False, True):  "Niche themes",
            (True,  False): "Emerging themes",
            (False, False): "Basic themes",
        }

        for c in cluster_stats:
            high_centrality = c["centrality"] >= median_centrality
            high_density    = c["density"]    >= median_density
            c["quadrant"]   = quadrant_map[(high_centrality, high_density)]

        return sorted(cluster_stats, key=lambda x: x["centrality"], reverse=True)


    @staticmethod
    def create_bibliographic_coupling_network(
        documents: pd.DataFrame,
        min_shared: int = 1,
        max_nodes: int = 300,
    ) -> nx.Graph:
        """
        Construye una red de Bibliographic Coupling (Kessler, 1963).

        Dos documentos están acoplados si comparten referencias bibliográficas.
        El peso de la arista es el número de referencias compartidas normalizado
        por la similitud de Jaccard: |refs_A ∩ refs_B| / |refs_A ∪ refs_B|.

        Requiere campo 'references' (lista de strings) en el DataFrame.
        """
        G = nx.Graph()
        if 'references' not in documents.columns or documents.empty:
            return G

        doc_refs: Dict[str, set] = {}
        doc_titles: Dict[str, str] = {}

        for idx, row in documents.iterrows():
            refs = row.get('references', [])
            if not isinstance(refs, list) or not refs:
                continue
            # Normalizar referencias: lowercase, strip
            normalized = {str(r).lower().strip() for r in refs if r}
            if not normalized:
                continue
            doc_id = str(row.get('doi', '') or row.get('title', '') or idx)
            title = str(row.get('title', f'Doc_{idx}'))[:80]
            doc_refs[doc_id] = normalized
            doc_titles[doc_id] = title

        # Limitar a los N documentos con más referencias (red más densa y útil)
        if len(doc_refs) > max_nodes:
            top_ids = sorted(doc_refs, key=lambda d: len(doc_refs[d]), reverse=True)[:max_nodes]
            doc_refs = {d: doc_refs[d] for d in top_ids}
            doc_titles = {d: doc_titles[d] for d in top_ids}

        doc_ids = list(doc_refs.keys())
        for i, j in combinations(range(len(doc_ids)), 2):
            id_a, id_b = doc_ids[i], doc_ids[j]
            refs_a, refs_b = doc_refs[id_a], doc_refs[id_b]
            shared = refs_a & refs_b
            if len(shared) < min_shared:
                continue

            union = refs_a | refs_b
            jaccard = len(shared) / len(union) if union else 0.0

            t_a = doc_titles[id_a]
            t_b = doc_titles[id_b]
            if not G.has_node(t_a):
                G.add_node(t_a, doc_id=id_a, n_refs=len(refs_a))
            if not G.has_node(t_b):
                G.add_node(t_b, doc_id=id_b, n_refs=len(refs_b))
            G.add_edge(t_a, t_b, weight=len(shared), jaccard=round(jaccard, 4))

        return G

    @staticmethod
    def create_cocitation_network(
        documents: pd.DataFrame,
        min_cocitations: int = 2,
        max_refs: int = 500,
    ) -> nx.Graph:
        """
        Construye una red de Co-citación (Small, 1973).

        Dos referencias son co-citadas si aparecen juntas en la lista de referencias
        de al menos `min_cocitations` documentos del corpus.

        El peso de la arista es el número de co-citas.
        La fuerza de asociación normaliza: s(i,j) = c_ij / (c_i * c_j).
        """
        G = nx.Graph()
        if 'references' not in documents.columns or documents.empty:
            return G

        ref_freq: Dict[str, int] = defaultdict(int)
        pair_freq: Dict[Tuple[str, str], int] = defaultdict(int)

        for _, row in documents.iterrows():
            refs = row.get('references', [])
            if not isinstance(refs, list) or len(refs) < 2:
                continue
            norm_refs = list({str(r).lower().strip() for r in refs if r})[:50]

            for ref in norm_refs:
                ref_freq[ref] += 1
            for r1, r2 in combinations(sorted(norm_refs), 2):
                pair_freq[(r1, r2)] += 1

        # Filtrar referencias poco frecuentes para acotar el grafo
        top_refs = {r for r, f in ref_freq.items() if f >= 2}
        if len(top_refs) > max_refs:
            top_refs = set(sorted(top_refs, key=lambda r: ref_freq[r], reverse=True)[:max_refs])

        for (r1, r2), cocit in pair_freq.items():
            if cocit < min_cocitations:
                continue
            if r1 not in top_refs or r2 not in top_refs:
                continue

            if not G.has_node(r1):
                G.add_node(r1, weight=ref_freq[r1])
            if not G.has_node(r2):
                G.add_node(r2, weight=ref_freq[r2])

            freq_r1 = ref_freq[r1]
            freq_r2 = ref_freq[r2]
            assoc = round(cocit / (freq_r1 * freq_r2), 6) if freq_r1 * freq_r2 > 0 else 0.0
            G.add_edge(r1, r2, weight=cocit, association_strength=assoc)

        # Detección de comunidades
        if G.number_of_nodes() > 0:
            try:
                from networkx.algorithms.community import greedy_modularity_communities
                communities = greedy_modularity_communities(G, weight='weight')
                for cid, community in enumerate(communities):
                    for node in community:
                        G.nodes[node]['cluster'] = cid
            except Exception:
                for node in G.nodes():
                    G.nodes[node]['cluster'] = 0

        return G


# Funciones de compatibilidad para imports existentes
create_coauthorship_network = NetworkBuilder.create_coauthorship_network
create_keyword_network = NetworkBuilder.create_keyword_network
create_copapers_network = NetworkBuilder.create_copapers_network
network_to_dict = NetworkBuilder.network_to_dict
get_network_stats = NetworkBuilder.get_network_stats
calculate_thematic_map = NetworkBuilder.calculate_thematic_map
create_bibliographic_coupling_network = NetworkBuilder.create_bibliographic_coupling_network
create_cocitation_network = NetworkBuilder.create_cocitation_network