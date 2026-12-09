"""
Projeta o grafo bipartido PESSOA<->EMPRESA num grafo ponderado EMPRESA<->EMPRESA,
pronto para deteccao de comunidades (clusters = grupos economicos).

Peso de uma aresta empresa A -- empresa B:

    peso(A, B) = SOMA  w_papel(p,A) * w_papel(p,B) * especificidade(p)
                  p em comum

  - w_papel        : forca do tipo de vinculo (ver pesos.py). Socio>>procurador.
  - especificidade : 1 / log2(1 + grau(p))  -> penaliza "hubs" (despachantes,
                     socios profissionais de centenas de empresas) que criariam
                     pontes falsas entre grupos sem relacao. E' o termo IDF.

Controles (validas de ruido):
  - CAP_GRAU        : pessoas com grau > CAP_GRAU nao geram pares (sao hub puro e
                      explodiriam o numero de pares em O(grau^2)).
  - MIN_PESO_ARESTA : arestas empresa-empresa abaixo disso sao descartadas.

Entrada : arestas.csv  (cnpj_basico ; socio_id ; qualificacao ; peso)
Saida   : grafo_empresas.csv  (empresa_a ; empresa_b ; peso)
"""

from caminhos import dados, out
import csv
import math
from collections import defaultdict

import pandas as pd

from pesos import w_papel

ARQUIVO_ARESTAS = out("arestas.csv")
ARQUIVO_SOCIOS = dados("socios.SOCIOCSV")
GRAFO_EMPRESAS = out("grafo_empresas.csv")

CHUNKSIZE = 500_000
CAP_GRAU = 25
MIN_PESO_ARESTA = 0.10

# Arestas de PROPRIEDADE DIRETA (PJ sócia de PJ, identificador "1" no SOCIOCSV).
# Sinal mais forte de grupo: peso = PREMIO_DIRETO * w_papel(qualif), aplicado UMA vez,
# SEM especificidade e SEM cap de hub (holding dona de N empresas é o grupo, não ruído).
INCLUIR_DIRETAS = True
PREMIO_DIRETO = 2.0

# Indices das colunas no SOCIOCSV (arquivo sem cabecalho)
COL_S_BASICO = 0
COL_S_IDENTIFICADOR = 1
COL_S_DOC = 3            # CNPJ (14 digitos) da PJ socia, quando identificador == "1"
COL_S_QUALIFICACAO = 4


def _carregar_pessoas(arquivo_arestas):
    """Le arestas.csv e devolve:
       pessoas : lista de listas [(emp_id_int, w_papel), ...] por pessoa
       empresas: lista que mapeia emp_id_int -> string da empresa ("E:...")
    As empresas viram inteiros para economizar RAM nos pares."""
    pessoa_idx = {}            # socio_id  -> int
    empresa_idx = {}           # "E:..."   -> int
    empresas = []              # int       -> "E:..."
    pessoas = []               # int       -> [(emp_int, peso), ...]

    leitor = pd.read_csv(
        arquivo_arestas, sep=";", dtype=str,
        keep_default_na=False, chunksize=CHUNKSIZE,
    )
    lidas = 0
    for chunk in leitor:
        for emp, soc, peso in zip(chunk["cnpj_basico"], chunk["socio_id"],
                                  chunk["peso"]):
            ie = empresa_idx.get(emp)
            if ie is None:
                ie = len(empresas)
                empresa_idx[emp] = ie
                empresas.append(emp)

            ip = pessoa_idx.get(soc)
            if ip is None:
                ip = len(pessoas)
                pessoa_idx[soc] = ip
                pessoas.append([])
            pessoas[ip].append((ie, float(peso)))
        lidas += len(chunk)
        print(f"  carregadas {lidas} arestas...", flush=True)

    print(f"  {len(pessoas)} pessoas, {len(empresas)} empresas em memoria")
    return pessoas, empresas, empresa_idx


def _projetar(pessoas):
    """Acumula o peso de cada par de empresas. Devolve dict {(a,b): peso}."""
    pares = defaultdict(float)
    ignoradas_hub = 0
    for i, vinculos in enumerate(pessoas):
        grau = len(vinculos)
        if grau < 2:
            continue                       # pessoa de 1 empresa nao gera par
        if grau > CAP_GRAU:
            ignoradas_hub += 1
            continue                       # hub: ruido + explosao O(grau^2)

        espec = 1.0 / math.log2(1 + grau)
        for a in range(grau):
            ea, wa = vinculos[a]
            for b in range(a + 1, grau):
                eb, wb = vinculos[b]
                chave = (ea, eb) if ea < eb else (eb, ea)
                pares[chave] += wa * wb * espec

        if (i + 1) % 500_000 == 0:
            print(f"  projetadas {i + 1} pessoas, {len(pares)} pares...",
                  flush=True)

    print(f"  {len(pares)} pares de empresas (hubs > {CAP_GRAU} ignorados: "
          f"{ignoradas_hub})")
    return pares


def _adicionar_diretas(pares, empresa_idx, empresas, arquivo_socios=ARQUIVO_SOCIOS):
    """Lê o SOCIOCSV (identificador '1' = PJ sócia) e SOMA arestas empresa->empresa
    diretas em `pares`. Adiciona ao espaço de índices novas empresas-sócias que ainda
    não estavam no grafo via pessoa. NÃO aplica especificidade nem cap de hub."""
    leitor = pd.read_csv(
        arquivo_socios, sep=";", encoding="latin1", header=None, dtype=str,
        keep_default_na=False, chunksize=CHUNKSIZE,
    )
    n = nos_novos = 0
    for chunk in leitor:
        pj = chunk[chunk[COL_S_IDENTIFICADOR] == "1"]
        for row in pj.itertuples(index=False, name=None):
            doc = row[COL_S_DOC].strip()
            if len(doc) != 14 or not doc.isdigit():
                continue                      # PJ estrangeira / doc inválido
            a = "E:" + row[COL_S_BASICO]
            b = "E:" + doc[:8]                # básico (8 primeiros) da PJ sócia
            if a == b:
                continue                      # ex.: cotas em tesouraria
            w = PREMIO_DIRETO * w_papel(row[COL_S_QUALIFICACAO])
            ia = empresa_idx.get(a)
            if ia is None:
                ia = len(empresas); empresa_idx[a] = ia; empresas.append(a); nos_novos += 1
            ib = empresa_idx.get(b)
            if ib is None:
                ib = len(empresas); empresa_idx[b] = ib; empresas.append(b); nos_novos += 1
            chave = (ia, ib) if ia < ib else (ib, ia)
            pares[chave] += w
            n += 1
    print(f"  {n} arestas diretas mescladas ({nos_novos} empresas novas no grafo)")


def gerar_grafo_empresas(arquivo_arestas=ARQUIVO_ARESTAS,
                         arquivo_saida=GRAFO_EMPRESAS):
    pessoas, empresas, empresa_idx = _carregar_pessoas(arquivo_arestas)
    pares = _projetar(pessoas)
    del pessoas
    if INCLUIR_DIRETAS:
        print("Mesclando arestas de propriedade direta (PJ sócia)...", flush=True)
        _adicionar_diretas(pares, empresa_idx, empresas)

    escritas = 0
    with open(arquivo_saida, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["empresa_a", "empresa_b", "peso"])
        for (a, b), peso in pares.items():
            if peso < MIN_PESO_ARESTA:
                continue
            escritor.writerow([empresas[a], empresas[b], f"{peso:.4f}"])
            escritas += 1

    print(f"Pronto: {escritas} arestas empresa-empresa em {arquivo_saida} "
          f"(corte MIN_PESO_ARESTA={MIN_PESO_ARESTA})")
    return escritas


if __name__ == "__main__":
    gerar_grafo_empresas()
