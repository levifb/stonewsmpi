"""
Tabela de PARES CANDIDATOS com features — base da avaliacao e do modelo de arestas.

Um par candidato e' qualquer par de empresas que divide uma pessoa (com ate
CAP_CANDIDATO empresas) ou em que uma e' socia da outra. Diferente da projecao
(projecao_empresas.py), aqui NADA e' cortado: os pares que o corte atual descarta
(peso < 0,10 ou pessoa com > 25 empresas) entram tambem, porque sao justamente os
casos em que a regra manual pode estar errando.

Por par, dois tipos de feature:

  grafo     : quantas pessoas em comum, papeis (dono/dono, diretor...), grau da
              pessoa compartilhada, participacao direta PJ->PJ, e o peso que a
              formula atual daria (peso_atual).
  cadastro  : mesmo endereco, municipio, CNAE, natureza, porte, nome parecido,
              razao entre capitais.

Universo: pares em que as duas empresas tem cadastro (empresas_info.csv), ou seja,
as ~2M empresas que ja estao em algum grupo. Empresas que so se ligam por hubs
ficaram fora do enriquecimento e nao entram aqui (limitacao conhecida).

Entrada : arestas.csv, socios.SOCIOCSV, empresas_info.csv, estabelecimentos_info.csv,
          clusters_empresas.csv
Saida   : pares_features.parquet
"""

import math
import re
import time

import numpy as np
import pandas as pd

from caminhos import dados, out
from pesos import w_papel

CAP_CANDIDATO = 100      # pessoa com mais empresas que isso nao gera candidato
CAP_ATUAL = 25           # o cap da formula atual (projecao_empresas.py)
PREMIO_DIRETO = 2.0      # idem projecao_empresas.py
MIN_PESO_ATUAL = 0.10    # idem

SAIDA = out("pares_features.parquet")

_STOP = {"LTDA", "EIRELI", "ME", "EPP", "SA", "S/A", "CIA", "DE", "DA", "DO", "DOS",
         "DAS", "E", "EM", "COMERCIO", "SERVICOS", "EMPREENDIMENTOS", "PARTICIPACOES",
         "HOLDING", "INDUSTRIA", "IMPORTACAO", "EXPORTACAO", "LIMITADA", "UNIPESSOAL"}


def _log(msg, t0=[time.time()]):
    print(f"[{time.time() - t0[0]:6.0f}s] {msg}", flush=True)


def _tokens(s):
    s = re.sub(r"[^A-Z0-9 ]", " ", (s or "").upper())
    return frozenset(t for t in s.split() if len(t) >= 3 and t not in _STOP)


def carregar_cadastro():
    emp = pd.read_csv(out("empresas_info.csv"), sep=";", dtype=str, keep_default_na=False)
    est = pd.read_csv(out("estabelecimentos_info.csv"), sep=";", dtype=str,
                      keep_default_na=False,
                      usecols=["basico", "fantasia", "cnae", "endereco", "addr_key"])
    cad = emp.merge(est, on="basico", how="left").fillna("")
    cad["basico"] = cad["basico"].astype(np.int64)
    cad["capital"] = pd.to_numeric(cad["capital"], errors="coerce").fillna(0.0)
    cad["municipio"] = cad["endereco"].str.extract(r",\s*([^,]+/[A-Z]{2})\s*$")[0].fillna("")
    cad["cnae2"] = cad["cnae"].str[:2]
    cad["tokens"] = [_tokens(r + " " + f) for r, f in zip(cad["razao"], cad["fantasia"])]
    return cad.set_index("basico")


def pares_por_pessoa(validas):
    """Linhas (a, b, wa, wb, grau) para cada pessoa e cada par de empresas dela."""
    a = pd.read_csv(out("arestas.csv"), sep=";", keep_default_na=False,
                    dtype={"cnpj_basico": str, "socio_id": str,
                           "qualificacao": str, "peso": "float32"})
    a["emp"] = a["cnpj_basico"].str[2:].astype(np.int64)
    a["pid"] = a["socio_id"].astype("category").cat.codes.astype(np.int64)
    a["grau"] = a.groupby("pid")["pid"].transform("size")   # grau no grafo inteiro
    a = a[(a["grau"] >= 2) & (a["grau"] <= CAP_CANDIDATO) & a["emp"].isin(validas)]
    a = a[["pid", "emp", "peso", "grau"]].sort_values(["grau", "pid"])
    _log(f"{len(a)} vinculos de pessoas com 2..{CAP_CANDIDATO} empresas")

    blocos = []
    # agrupa pessoas pelo n de vinculos validos e gera os pares de forma vetorizada
    n_val = a.groupby("pid")["pid"].transform("size")
    a = a[n_val >= 2].assign(n=n_val[n_val >= 2]).sort_values(["n", "pid"])
    for n, sub in a.groupby("n", sort=True):
        emp = sub["emp"].to_numpy().reshape(-1, n)
        w = sub["peso"].to_numpy().reshape(-1, n)
        g = sub["grau"].to_numpy().reshape(-1, n)[:, 0]
        i, j = np.triu_indices(n, 1)
        ea, eb, wa, wb = emp[:, i], emp[:, j], w[:, i], w[:, j]
        troca = ea > eb
        ea2, eb2 = np.where(troca, eb, ea), np.where(troca, ea, eb)
        wa2, wb2 = np.where(troca, wb, wa), np.where(troca, wa, wb)
        blocos.append(pd.DataFrame({
            "a": ea2.ravel(), "b": eb2.ravel(),
            "wa": wa2.ravel(), "wb": wb2.ravel(),
            "grau": np.repeat(g, len(i))}))
    p = pd.concat(blocos, ignore_index=True)
    return p[p["a"] != p["b"]]


def agregar_pessoas(p):
    p["prod"] = p["wa"] * p["wb"]
    p["espec"] = 1.0 / np.log2(1 + p["grau"])
    p["contrib_atual"] = np.where(p["grau"] <= CAP_ATUAL, p["prod"] * p["espec"], 0.0)
    p["dono_dono"] = (p["wa"] == 1.0) & (p["wb"] == 1.0)
    p["algum_ruido"] = (p["wa"] <= 0.05) | (p["wb"] <= 0.05)
    p["hub"] = p["grau"] > CAP_ATUAL
    g = p.groupby(["a", "b"], sort=False)
    return g.agg(n_pessoas=("grau", "size"),
                 n_dono_dono=("dono_dono", "sum"),
                 n_com_ruido=("algum_ruido", "sum"),
                 n_via_hub=("hub", "sum"),
                 max_prod_papel=("prod", "max"),
                 min_grau=("grau", "min"),
                 max_grau=("grau", "max"),
                 max_espec=("espec", "max"),
                 peso_pessoas=("contrib_atual", "sum")).reset_index()


def pares_diretos(validas):
    """PJ socia de PJ (identificador '1' no SOCIOCSV)."""
    blocos = []
    for ch in pd.read_csv(dados("socios.SOCIOCSV"), sep=";", encoding="latin1",
                          header=None, dtype=str, keep_default_na=False,
                          usecols=[0, 1, 3, 4], chunksize=1_000_000):
        pj = ch[(ch[1] == "1") & (ch[3].str.len() == 14)]
        blocos.append(pd.DataFrame({"x": pj[0].astype(np.int64),
                                    "y": pj[3].str[:8].astype(np.int64),
                                    "w": pj[4].map(w_papel)}))
    d = pd.concat(blocos, ignore_index=True)
    d = d[(d["x"] != d["y"]) & d["x"].isin(validas) & d["y"].isin(validas)]
    d["a"], d["b"] = np.minimum(d["x"], d["y"]), np.maximum(d["x"], d["y"])
    return d.groupby(["a", "b"]).agg(n_diretas=("w", "size"),
                                     max_w_direta=("w", "max"),
                                     soma_w_direta=("w", "sum")).reset_index()


def features_cadastro(df, cad):
    A = cad.reindex(df["a"].to_numpy())
    B = cad.reindex(df["b"].to_numpy())

    def igual(col):
        x, y = A[col].to_numpy(), B[col].to_numpy()
        return ((x == y) & (x != "")).astype(np.int8)

    df["mesmo_endereco"] = igual("addr_key")
    df["mesmo_municipio"] = igual("municipio")
    df["mesmo_cnae"] = igual("cnae")
    df["mesma_divisao_cnae"] = igual("cnae2")
    df["mesma_natureza"] = igual("natureza")
    df["mesmo_porte"] = igual("porte")
    ta, tb = A["tokens"].to_numpy(), B["tokens"].to_numpy()
    df["jaccard_nome"] = np.fromiter(
        (len(x & y) / len(x | y) if (x and y) else 0.0 for x, y in zip(ta, tb)),
        dtype=np.float32, count=len(df))
    ca, cb = A["capital"].to_numpy(), B["capital"].to_numpy()
    df["log_razao_capital"] = np.abs(np.log1p(ca) - np.log1p(cb)).astype(np.float32)
    df["log_capital_min"] = np.log1p(np.minimum(ca, cb)).astype(np.float32)
    return df


def main():
    _log("carregando cadastro...")
    cad = carregar_cadastro()
    validas = cad.index.to_numpy()
    _log(f"{len(cad)} empresas com cadastro")

    p = pares_por_pessoa(validas)
    _log(f"{len(p)} linhas pessoa-par")
    pp = agregar_pessoas(p)
    del p
    _log(f"{len(pp)} pares via pessoa")

    dd = pares_diretos(validas)
    _log(f"{len(dd)} pares diretos PJ->PJ")

    df = pp.merge(dd, on=["a", "b"], how="outer")
    for c in ["n_pessoas", "n_dono_dono", "n_com_ruido", "n_via_hub", "n_diretas"]:
        df[c] = df[c].fillna(0).astype(np.int32)
    for c in ["max_prod_papel", "max_espec", "peso_pessoas", "max_w_direta", "soma_w_direta"]:
        df[c] = df[c].fillna(0.0).astype(np.float32)
    for c in ["min_grau", "max_grau"]:
        df[c] = df[c].fillna(0).astype(np.int32)

    # o que a regra manual de hoje faz com o par
    df["peso_atual"] = (df["peso_pessoas"] + PREMIO_DIRETO * df["soma_w_direta"]).astype(np.float32)
    df["aresta_atual"] = (df["peso_atual"] >= MIN_PESO_ATUAL).astype(np.int8)

    # grupo atual de cada lado (para avaliar a clusterizacao)
    cl = pd.read_csv(out("clusters_empresas.csv"), sep=";", dtype=str)
    cl = pd.Series(cl["cluster"].astype(np.int64).to_numpy(),
                   index=cl["empresa"].str[2:].astype(np.int64))
    df["cluster_a"] = cl.reindex(df["a"].to_numpy()).fillna(-1).astype(np.int64).to_numpy()
    df["cluster_b"] = cl.reindex(df["b"].to_numpy()).fillna(-1).astype(np.int64).to_numpy()

    df = features_cadastro(df, cad)
    df.to_parquet(SAIDA, index=False)
    _log(f"Pronto: {len(df)} pares -> {SAIDA}")
    print(df.describe().T.to_string())


if __name__ == "__main__":
    main()
