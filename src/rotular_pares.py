"""
Conjunto de avaliacao: pares de empresas rotulados ("mesmo grupo economico?") pelo
Gemini, a partir de uma amostra ESTRATIFICADA de pares_features.parquet.

Por que estratificar: 80% dos candidatos sao arestas fortes e obvias. Uma amostra
aleatoria quase nao teria os casos dificeis (ligacoes cortadas, hubs, arestas entre
grupos), que sao justamente onde a regra manual pode errar. Cada par guarda o peso
do seu estrato (tamanho do estrato / tamanho da amostra) para as metricas poderem
ser reponderadas para a populacao.

O LLM ve uma "ficha" do par: cadastro das duas empresas + as pessoas em comum, com
papel e em quantas empresas cada uma aparece + participacao direta PJ->PJ. Decide
SIM/NAO/INCERTO. Varias fichas por chamada (LOTE) para caber na cota gratuita.

Saidas:
  output/pares_amostra.parquet    a amostra, com estrato e peso
  output/pares_llm.jsonl          respostas do LLM (append; o script e' retomavel)
  output/pares_rotulados.parquet  amostra + rotulo
  output/revisao_humana.csv       60 pares SEM a resposta do LLM, para revisao cega
"""

import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from caminhos import dados, out
import rotulador_llm

POR_ESTRATO = 250
LOTE = 10
THREADS = 3
SEED = 7
N_REVISAO = 60
PROMPT_VERSAO = "pares-v1"

AMOSTRA = out("pares_amostra.parquet")
RESPOSTAS = out("pares_llm.jsonl")
ROTULADOS = out("pares_rotulados.parquet")
REVISAO = out("revisao_humana.csv")


def estrato(df):
    corte = df["aresta_atual"] == 0
    return np.select(
        [corte & (df["n_via_hub"] > 0) & (df["n_diretas"] == 0),
         corte,
         (df["n_diretas"] > 0),
         (df["cluster_a"] != df["cluster_b"]),
         df["peso_atual"] < 0.4,
         df["peso_atual"] < 0.7],
        ["cortado_hub", "cortado_fraco", "direta", "entre_grupos",
         "aresta_fraca", "aresta_media"],
        "aresta_forte")


def amostrar():
    df = pd.read_parquet(out("pares_features.parquet"))
    df["estrato"] = estrato(df)
    tam = df["estrato"].value_counts()
    am = df.sample(frac=1, random_state=SEED).groupby("estrato").head(POR_ESTRATO)
    am["peso_amostral"] = am["estrato"].map(tam) / am["estrato"].map(am["estrato"].value_counts())
    am = am.sample(frac=1, random_state=SEED).reset_index(drop=True)
    am["par_id"] = am["a"].astype(str) + "-" + am["b"].astype(str)
    print("tamanho dos estratos na populacao:\n" + tam.to_string())
    am.to_parquet(AMOSTRA, index=False)
    return am


def montar_fichas(am):
    """Texto de cada par: cadastro + pessoas em comum + participacao direta."""
    emps = set(am["a"]) | set(am["b"])
    quals = pd.read_csv(dados("qualificacoes.QUALSCSV"), sep=";", header=None,
                        dtype=str, encoding="latin1")
    quals = dict(zip(quals[0], quals[1]))

    ar = pd.read_csv(out("arestas.csv"), sep=";", dtype=str, keep_default_na=False)
    grau = ar.groupby("socio_id").size()
    ar["emp"] = ar["cnpj_basico"].str[2:].astype(np.int64)
    ar = ar[ar["emp"].isin(emps)]
    por_emp = {e: dict(zip(g["socio_id"], g["qualificacao"])) for e, g in ar.groupby("emp")}

    cad = pd.read_csv(out("empresas_info.csv"), sep=";", dtype=str, keep_default_na=False)
    cad = cad[cad["basico"].astype(np.int64).isin(emps)]
    est = pd.read_csv(out("estabelecimentos_info.csv"), sep=";", dtype=str,
                      keep_default_na=False,
                      usecols=["basico", "fantasia", "cnae_nome", "endereco"])
    cad = cad.merge(est, on="basico", how="left").fillna("")
    cad = {int(r.basico): r for r in cad.itertuples()}

    diretas = {}
    for ch in pd.read_csv(dados("socios.SOCIOCSV"), sep=";", encoding="latin1",
                          header=None, dtype=str, keep_default_na=False,
                          usecols=[0, 1, 2, 3, 4], chunksize=1_000_000):
        pj = ch[(ch[1] == "1") & (ch[3].str.len() == 14)]
        for x, nome, doc, q in zip(pj[0], pj[2], pj[3], pj[4]):
            x, y = int(x), int(doc[:8])
            if x in emps and y in emps:
                diretas.setdefault((min(x, y), max(x, y)), []).append(
                    f"{nome.strip()} é sócia de {x:08d} como {quals.get(q, q)}")

    def empresa(e):
        r = cad.get(e)
        if r is None:
            return f"{e:08d} (sem cadastro)"
        fant = f" / fantasia: {r.fantasia}" if r.fantasia else ""
        return (f"{e:08d} {r.razao}{fant} | {r.cnae_nome or 'CNAE ?'} | "
                f"{r.endereco or 'endereço ?'} | capital R$ {r.capital} | "
                f"{r.natureza} | porte {r.porte}")

    fichas = {}
    for row in am.itertuples():
        a, b = row.a, row.b
        pa, pb = por_emp.get(a, {}), por_emp.get(b, {})
        comuns = []
        for s in sorted(set(pa) & set(pb)):
            nome = s.split("|", 1)[-1]
            comuns.append(f"{nome} (aparece em {grau[s]} empresas): "
                          f"{quals.get(pa[s], pa[s])} na A, {quals.get(pb[s], pb[s])} na B")
        linhas = [f"A: {empresa(a)}", f"B: {empresa(b)}"]
        if comuns:
            linhas.append("Pessoas em comum: " + "; ".join(comuns[:8]))
        if (a, b) in diretas:
            linhas.append("Participação direta: " + "; ".join(diretas[(a, b)][:3]))
        fichas[row.par_id] = "\n".join(linhas)
    return fichas


_SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "par_id": {"type": "STRING"},
            "mesmo_grupo": {"type": "STRING", "enum": ["sim", "nao", "incerto"]},
            "confianca": {"type": "STRING", "enum": ["alta", "media", "baixa"]},
            "motivo": {"type": "STRING"},
        },
        "required": ["par_id", "mesmo_grupo", "confianca", "motivo"],
    },
}


def _prompt(lote, fichas):
    blocos = "\n\n".join(f"### par_id {pid}\n{fichas[pid]}" for pid in lote)
    return (
        "Você é analista de crédito e avalia se duas empresas brasileiras pertencem ao "
        "MESMO GRUPO ECONÔMICO: estão sob controle comum de fato (mesmos donos, mesma "
        "família ou uma controla a outra) e funcionam como um conjunto.\n\n"
        "NÃO basta compartilhar alguém. Contadores, procuradores, advogados e "
        "administradores profissionais aparecem em dezenas de empresas sem relação; "
        "uma pessoa presente em muitas empresas é um sinal fraco. Sócios em comum "
        "com nomes de família, mesmo endereço, nomes parecidos ou setores "
        "complementares reforçam. Use 'incerto' só quando a ficha não permitir decidir.\n\n"
        f"{blocos}\n\n"
        "Para CADA par_id acima, responda mesmo_grupo (sim/nao/incerto), confianca "
        "(alta/media/baixa) e motivo em uma frase."
    )


_trava = threading.Lock()


def rotular(am, fichas):
    feitos = set()
    if os.path.exists(RESPOSTAS):
        with open(RESPOSTAS, encoding="utf-8") as f:
            feitos = {json.loads(l)["par_id"] for l in f if l.strip()}
    pend = [p for p in am["par_id"] if p not in feitos]
    lotes = [pend[i:i + LOTE] for i in range(0, len(pend), LOTE)]
    print(f"{len(feitos)} já rotulados; {len(pend)} pendentes em {len(lotes)} chamadas")

    def um(lote):
        try:
            resp, met = rotulador_llm.chamar_gemini_json(_prompt(lote, fichas), _SCHEMA,
                                                         tentativas=5)
        except Exception as e:
            print(f"  lote falhou ({type(e).__name__}: {str(e)[:120]})", flush=True)
            return 0
        validos = {r["par_id"]: r for r in resp if r.get("par_id") in lote}
        with _trava, open(RESPOSTAS, "a", encoding="utf-8") as f:
            for pid, r in validos.items():
                r.update(modelo=rotulador_llm.MODELO, prompt=PROMPT_VERSAO,
                         latencia_lote_s=met["latencia_s"], tokens_entrada=met["tokens_entrada"],
                         tokens_saida=met["tokens_saida"], n_lote=len(lote))
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return len(validos)

    ini, n = time.time(), 0
    with ThreadPoolExecutor(THREADS) as ex:
        for i, k in enumerate(ex.map(um, lotes), 1):
            n += k
            if i % 10 == 0 or i == len(lotes):
                print(f"  {i}/{len(lotes)} chamadas, {n} pares, {time.time() - ini:.0f}s",
                      flush=True)


def consolidar(am, fichas):
    rs = pd.read_json(RESPOSTAS, lines=True).drop_duplicates("par_id", keep="last")
    df = am.merge(rs, on="par_id", how="inner")
    df["ficha"] = df["par_id"].map(fichas)
    df.to_parquet(ROTULADOS, index=False)
    print(f"{len(df)} pares rotulados -> {ROTULADOS}")
    print(pd.crosstab(df["estrato"], df["mesmo_grupo"], margins=True).to_string())

    if not os.path.exists(REVISAO):          # nunca sobrescreve a revisão do usuário
        por = N_REVISAO // df["estrato"].nunique() + 1
        rev = (df.sample(frac=1, random_state=SEED).groupby("estrato").head(por)
                 .head(N_REVISAO))
        rev = rev[["par_id", "ficha"]].assign(sua_resposta="", comentario="")
        rev.to_csv(REVISAO, index=False, sep=";", encoding="utf-8-sig")
        print(f"revisão cega com {len(rev)} pares -> {REVISAO}")


def main():
    am = pd.read_parquet(AMOSTRA) if os.path.exists(AMOSTRA) else amostrar()
    print("montando fichas...", flush=True)
    fichas = montar_fichas(am)
    if "--so-consolidar" not in sys.argv:
        rotular(am, fichas)
    consolidar(am, fichas)


if __name__ == "__main__":
    main()
