"""
Deteccao de comunidades (grupos economicos) sobre grafo_empresas.csv.

Usa Louvain. Prefere python-igraph (backend em C, escala para milhoes de nos);
cai para networkx se igraph nao estiver instalado.

Entrada : grafo_empresas.csv  (empresa_a ; empresa_b ; peso)
Saida   : clusters_empresas.csv  (empresa ; cluster ; tamanho_cluster)

Instalar o backend rapido:  pip install python-igraph
"""

from caminhos import out
import csv
from collections import Counter

GRAFO_EMPRESAS = out("grafo_empresas.csv")
SAIDA_CLUSTERS = out("clusters_empresas.csv")
SEED = 42

# Resolucao do Louvain. >1 quebra comunidades grandes em grupos menores e mais
# coesos; <1 funde. Suba se aparecerem "blobs" gigantes (ex.: 1.5, 2.0).
RESOLUCAO = 2.0


def _ler_arestas(arquivo):
    arestas, pesos = [], []
    with open(arquivo, "r", encoding="utf-8") as f:
        leitor = csv.reader(f, delimiter=";")
        next(leitor, None)                         # cabecalho
        for a, b, peso in leitor:
            arestas.append((a, b))
            pesos.append(float(peso))
    return arestas, pesos


def _clusters_igraph(arestas, pesos):
    import random
    import igraph as ig
    # o igraph sorteia a ordem dos nos com o `random` do Python; sem isso cada
    # execucao da um particionamento um pouco diferente
    random.seed(SEED)
    g = ig.Graph.TupleList(
        ((a, b, w) for (a, b), w in zip(arestas, pesos)),
        weights=True, directed=False,
    )
    try:
        part = g.community_multilevel(weights=g.es["weight"],
                                      resolution=RESOLUCAO)
    except TypeError:
        # versoes antigas do igraph nao tem o parametro resolution
        part = g.community_multilevel(weights=g.es["weight"])
    return {g.vs[v]["name"]: c for c, comp in enumerate(part) for v in comp}


def _clusters_networkx(arestas, pesos):
    import networkx as nx
    from networkx.algorithms.community import louvain_communities
    g = nx.Graph()
    for (a, b), w in zip(arestas, pesos):
        g.add_edge(a, b, weight=w)
    comps = louvain_communities(g, weight="weight", seed=SEED)
    return {no: c for c, comp in enumerate(comps) for no in comp}


def gerar_clusters(arquivo_grafo=GRAFO_EMPRESAS, arquivo_saida=SAIDA_CLUSTERS):
    print("Lendo grafo de empresas...", flush=True)
    arestas, pesos = _ler_arestas(arquivo_grafo)
    print(f"  {len(arestas)} arestas", flush=True)

    try:
        print("Rodando Louvain (igraph)...", flush=True)
        rotulo = _clusters_igraph(arestas, pesos)
    except ImportError:
        print("igraph ausente -> usando networkx (mais lento). "
              "Para acelerar: pip install python-igraph", flush=True)
        rotulo = _clusters_networkx(arestas, pesos)

    tamanhos = Counter(rotulo.values())
    with open(arquivo_saida, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["empresa", "cluster", "tamanho_cluster"])
        for empresa, c in sorted(rotulo.items(), key=lambda kv: (-tamanhos[kv[1]], kv[1])):
            escritor.writerow([empresa, c, tamanhos[c]])

    n_clusters = len(tamanhos)
    maiores = tamanhos.most_common(5)
    print(f"Pronto: {len(rotulo)} empresas em {n_clusters} clusters -> {arquivo_saida}")
    print(f"  maiores clusters (cluster, tamanho): {maiores}")
    return rotulo


if __name__ == "__main__":
    gerar_clusters()
