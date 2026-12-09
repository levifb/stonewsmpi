"""
Modelo de arestas: aprende P(mesmo grupo | features do par) com os rotulos do LLM e
usa essa probabilidade como peso do grafo antes do Louvain. Compara com a regra
manual de hoje (w_papel + IDF + cap de hub + corte em 0,10).

Avaliacao honesta, em dois niveis, sempre com validacao cruzada (GroupKFold):

  aresta   : o modelo separa "mesmo grupo" de "nao" melhor que o peso_atual?
             (ROC-AUC e precisao/recall no limiar)
  cluster  : em cada fold, treina sem os pares do fold, preve os ~2,9M pares,
             roda o Louvain no grafo resultante e mede, SO nos pares do fold,
             se "mesmo cluster" bate com o rotulo. Nenhum par avaliado foi visto
             no treino.

Metricas reponderadas pelo peso amostral de cada estrato (a amostra super-representa
os casos dificeis de proposito).

Entrada : pares_features.parquet, pares_rotulados.parquet
Saida   : avaliacao.json, avaliacao.md, clusters_modelo.csv
"""

import json
import random
import sys
import time

import igraph as ig
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from caminhos import out

SEED = 42
RESOLUCAO = 2.0          # a mesma do clusters.py
LIMIAR = 0.5             # p abaixo disso: a aresta sai do grafo
K = 5
INCERTO_NAO = "--incerto-como-nao" in sys.argv
SUF = "_incerto_nao" if INCERTO_NAO else ""

FEATURES = [
    "n_pessoas", "n_dono_dono", "n_com_ruido", "n_via_hub", "max_prod_papel",
    "min_grau", "max_grau", "max_espec", "peso_pessoas", "n_diretas",
    "max_w_direta", "soma_w_direta", "peso_atual",
    "mesmo_endereco", "mesmo_municipio", "mesmo_cnae", "mesma_divisao_cnae",
    "mesma_natureza", "mesmo_porte", "jaccard_nome", "log_razao_capital",
    "log_capital_min",
]


def _log(msg, t0=[time.time()]):
    print(f"[{time.time() - t0[0]:6.0f}s] {msg}", flush=True)


def louvain(a, b, w):
    """Mesmo algoritmo e resolucao do pipeline. Devolve {empresa: cluster}."""
    random.seed(SEED)
    nos, inv = np.unique(np.concatenate([a, b]), return_inverse=True)
    arestas = np.stack([inv[:len(a)], inv[len(a):]], axis=1)
    g = ig.Graph(n=len(nos), edges=arestas, directed=False)
    part = g.community_multilevel(weights=list(w), resolution=RESOLUCAO)
    return pd.Series(np.asarray(part.membership), index=nos)


def mesmo_cluster(memb, a, b):
    ca = memb.reindex(a).to_numpy()
    cb = memb.reindex(b).to_numpy()
    # empresa fora do grafo = grupo sozinha: so "mesmo cluster" se for ela mesma
    return (ca == cb) & ~np.isnan(ca)


def metricas(y, pred, w):
    y, pred, w = np.asarray(y, bool), np.asarray(pred, bool), np.asarray(w, float)
    tp = (w * (y & pred)).sum()
    p = tp / max((w * pred).sum(), 1e-9)
    r = tp / max((w * y).sum(), 1e-9)
    f1 = 2 * p * r / max(p + r, 1e-9)
    return {"precisao": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "acuracia": round((w * (y == pred)).sum() / w.sum(), 4)}


DIFICEIS = ["aresta_fraca", "aresta_media", "cortado_fraco", "cortado_hub",
            "entre_grupos"]
N_BOOT = 1000


def bootstrap_delta(y, pa, pb, w, auc=False):
    """IC 95% de (metrica de b) - (metrica de a), reamostrando pares.
    auc=True: pa/pb sao scores e a metrica e' ROC-AUC; senao F1 de predicoes."""
    rng = np.random.default_rng(SEED)
    y, w = np.asarray(y, bool), np.asarray(w, float)
    pa, pb = np.asarray(pa), np.asarray(pb)
    f = (lambda yy, p, ww: roc_auc_score(yy, p, sample_weight=ww)) if auc else         (lambda yy, p, ww: metricas(yy, p, ww)["f1"])
    ds = []
    for _ in range(N_BOOT):
        i = rng.integers(0, len(y), len(y))
        if auc and y[i].all() or not y[i].any():
            continue
        ds.append(f(y[i], pb[i], w[i]) - f(y[i], pa[i], w[i]))
    lo, hi = np.percentile(ds, [2.5, 97.5])
    return {"delta": round(float(f(y, pb, w) - f(y, pa, w)), 4),
            "ic95": [round(float(lo), 4), round(float(hi), 4)]}


def modelo():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                          max_leaf_nodes=15, l2_regularization=1.0,
                                          random_state=SEED)


def main():
    todos = pd.read_parquet(out("pares_features.parquet"))
    rot = pd.read_parquet(out("pares_rotulados.parquet"))
    n_incerto = int((rot["mesmo_grupo"] == "incerto").sum())
    if INCERTO_NAO:      # criterio conservador: sem evidencia, nao liga
        rot["mesmo_grupo"] = rot["mesmo_grupo"].replace("incerto", "nao")
    else:
        rot = rot[rot["mesmo_grupo"] != "incerto"].reset_index(drop=True)
    y = (rot["mesmo_grupo"] == "sim").to_numpy()
    w = rot["peso_amostral"].to_numpy()
    _log(f"{len(rot)} pares rotulados ({n_incerto} 'incerto' descartados), "
         f"{y.mean():.0%} sim na amostra, {np.average(y, weights=w):.0%} reponderado")

    # grupos do GroupKFold: pares que tocam o mesmo cluster ficam no mesmo fold
    grupos = rot["cluster_a"].to_numpy()
    folds = list(GroupKFold(n_splits=K).split(rot, y, grupos))

    A, B = todos["a"].to_numpy(), todos["b"].to_numpy()
    X_todos = todos[FEATURES]

    # --- baselines de clusterizacao (nao dependem de fold) -------------------
    _log("baseline: regra atual (peso_atual, corte 0,10) + Louvain")
    m = todos["aresta_atual"].to_numpy() == 1
    memb_atual = louvain(A[m], B[m], todos["peso_atual"].to_numpy()[m])
    pred_atual = mesmo_cluster(memb_atual, rot["a"], rot["b"])

    _log("baseline: componentes conexas com TODAS as ligacoes (sem peso, sem corte)")
    nos, inv = np.unique(np.concatenate([A, B]), return_inverse=True)
    g = ig.Graph(n=len(nos), edges=np.stack([inv[:len(A)], inv[len(A):]], 1))
    memb_cc = pd.Series(np.asarray(g.connected_components().membership), index=nos)
    pred_cc = mesmo_cluster(memb_cc, rot["a"], rot["b"])
    del g

    # --- modelo, fold a fold --------------------------------------------------
    p_oof = np.zeros(len(rot))
    pred_modelo = np.zeros(len(rot), bool)
    for k, (tr, te) in enumerate(folds, 1):
        clf = modelo().fit(rot.loc[tr, FEATURES], y[tr], sample_weight=w[tr])
        p_oof[te] = clf.predict_proba(rot.loc[te, FEATURES])[:, 1]
        p = clf.predict_proba(X_todos)[:, 1]
        keep = p >= LIMIAR
        memb = louvain(A[keep], B[keep], p[keep])
        pred_modelo[te] = mesmo_cluster(memb, rot.loc[te, "a"], rot.loc[te, "b"])
        _log(f"fold {k}/{K}: {keep.sum()} arestas, {memb.nunique()} clusters")

    # --- metricas -------------------------------------------------------------
    res = {"n_rotulados": int(len(rot)), "n_incerto": n_incerto,
           "incerto_como": "nao" if INCERTO_NAO else "descartado",
           "taxa_sim_reponderada": round(float(np.average(y, weights=w)), 4)}
    res["aresta"] = {
        "auc_peso_atual": round(roc_auc_score(y, rot["peso_atual"], sample_weight=w), 4),
        "auc_modelo": round(roc_auc_score(y, p_oof, sample_weight=w), 4),
        "regra_atual": metricas(y, rot["aresta_atual"] == 1, w),
        "modelo": metricas(y, p_oof >= LIMIAR, w),
    }
    res["cluster"] = {
        "componentes_conexas": metricas(y, pred_cc, w),
        "regra_atual_louvain": metricas(y, pred_atual, w),
        "modelo_louvain": metricas(y, pred_modelo, w),
    }
    dif = rot["estrato"].isin(DIFICEIS).to_numpy()
    res["cluster_dificeis"] = {
        "n": int(dif.sum()),
        "componentes_conexas": metricas(y[dif], pred_cc[dif], w[dif]),
        "regra_atual_louvain": metricas(y[dif], pred_atual[dif], w[dif]),
        "modelo_louvain": metricas(y[dif], pred_modelo[dif], w[dif]),
    }
    res["significancia"] = {
        "auc_aresta_modelo_menos_regra": bootstrap_delta(y, rot["peso_atual"], p_oof, w, auc=True),
        "f1_cluster_modelo_menos_regra": bootstrap_delta(y, pred_atual, pred_modelo, w),
        "f1_cluster_dificeis_modelo_menos_regra": bootstrap_delta(
            y[dif], pred_atual[dif], pred_modelo[dif], w[dif]),
    }
    por_estrato = []
    for e, idx in rot.groupby("estrato").groups.items():
        idx = np.asarray(idx)
        por_estrato.append({
            "estrato": e, "n": len(idx), "taxa_sim": round(float(y[idx].mean()), 3),
            "acerto_regra_atual": round(float((pred_atual[idx] == y[idx]).mean()), 3),
            "acerto_modelo": round(float((pred_modelo[idx] == y[idx]).mean()), 3)})
    res["por_estrato"] = por_estrato

    # --- modelo final (todos os rotulos) e o que ele aprendeu ---------------
    _log("modelo final + importancia por permutacao")
    final = modelo().fit(rot[FEATURES], y, sample_weight=w)
    imp = permutation_importance(final, rot[FEATURES], y, sample_weight=w,
                                 scoring="roc_auc", n_repeats=10, random_state=SEED)
    res["importancia"] = sorted(
        ({"feature": f, "queda_auc": round(float(m), 4)}
         for f, m in zip(FEATURES, imp.importances_mean)),
        key=lambda d: -d["queda_auc"])[:12]

    p = final.predict_proba(X_todos)[:, 1]
    keep = p >= LIMIAR
    memb = louvain(A[keep], B[keep], p[keep])
    tam = memb.value_counts()
    tam_atual = memb_atual.value_counts()
    res["grafo"] = {
        "atual": {"arestas": int(m.sum()), "clusters": int(len(tam_atual)),
                  "maior_cluster": int(tam_atual.iloc[0])},
        "modelo": {"arestas": int(keep.sum()), "clusters": int(len(tam)),
                   "maior_cluster": int(tam.iloc[0])},
        "arestas_recuperadas": int((keep & ~m).sum()),
        "arestas_removidas": int((~keep & m).sum()),
    }
    pd.DataFrame({"empresa": memb.index, "cluster": memb.to_numpy()}).to_csv(
        out("clusters_modelo" + SUF + ".csv"), sep=";", index=False)
    todos.assign(p_modelo=p.astype(np.float32))[["a", "b", "p_modelo"]].to_parquet(
        out("pares_p_modelo" + SUF + ".parquet"), index=False)

    with open(out("avaliacao" + SUF + ".json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    escrever_md(res)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def escrever_md(r):
    def linha(nome, m):
        return f"| {nome} | {m['precisao']:.1%} | {m['recall']:.1%} | {m['f1']:.1%} |"

    c, e, g = r["cluster"], r["aresta"], r["grafo"]
    md = [
        "# Avaliação — regra manual vs. modelo de arestas", "",
        f"{r['n_rotulados']} pares rotulados pelo Gemini (amostra estratificada, "
        f"{r['n_incerto']} 'incerto' {'tratados como não' if r['incerto_como'] == 'nao' else 'descartados'}). Métricas reponderadas para a "
        "população de pares candidatos; validação cruzada em 5 folds (GroupKFold).", "",
        "## Clusterização: \"mesmo cluster\" acerta \"mesmo grupo\"?", "",
        "| Método | Precisão | Recall | F1 |", "|---|---|---|---|",
        linha("Componentes conexas (todas as ligações)", c["componentes_conexas"]),
        linha("Regra manual + Louvain (hoje)", c["regra_atual_louvain"]),
        linha("Modelo + Louvain", c["modelo_louvain"]), "",
        f"### Só os casos difíceis ({r['cluster_dificeis']['n']} pares: ligações fracas, "
        "médias, cortadas e entre grupos)", "",
        "| Método | Precisão | Recall | F1 |", "|---|---|---|---|",
        linha("Componentes conexas", r["cluster_dificeis"]["componentes_conexas"]),
        linha("Regra manual + Louvain (hoje)", r["cluster_dificeis"]["regra_atual_louvain"]),
        linha("Modelo + Louvain", r["cluster_dificeis"]["modelo_louvain"]), "",
        "### A diferença é real? (bootstrap, 1000 reamostragens, IC 95%)", "",
        *[f"- {nome}: **{v['delta']:+.3f}** (IC 95%: {v['ic95'][0]:+.3f} a {v['ic95'][1]:+.3f})"
          + (" ✅ significativo" if v['ic95'][0] > 0 else " — inclui zero")
          for nome, v in [("AUC da aresta, modelo − regra", r["significancia"]["auc_aresta_modelo_menos_regra"]),
                          ("F1 de cluster, modelo − regra", r["significancia"]["f1_cluster_modelo_menos_regra"]),
                          ("F1 de cluster nos difíceis, modelo − regra", r["significancia"]["f1_cluster_dificeis_modelo_menos_regra"])]],
        "",
        "## Aresta: separar ligação real de ligação espúria", "",
        f"ROC-AUC do peso manual: **{e['auc_peso_atual']:.3f}** · "
        f"do modelo: **{e['auc_modelo']:.3f}**", "",
        "## Por estrato (acerto na amostra)", "",
        "| Estrato | n | % sim | Regra atual | Modelo |", "|---|---|---|---|---|",
        *[f"| {s['estrato']} | {s['n']} | {s['taxa_sim']:.0%} | "
          f"{s['acerto_regra_atual']:.0%} | {s['acerto_modelo']:.0%} |"
          for s in r["por_estrato"]], "",
        "## O que o modelo mais usa (queda de AUC ao embaralhar)", "",
        *[f"- `{i['feature']}`: {i['queda_auc']:.3f}" for i in r["importancia"]], "",
        "## Efeito no grafo", "",
        f"- Hoje: {g['atual']['arestas']:,} arestas, {g['atual']['clusters']:,} grupos, "
        f"maior com {g['atual']['maior_cluster']:,} empresas",
        f"- Modelo: {g['modelo']['arestas']:,} arestas, {g['modelo']['clusters']:,} grupos, "
        f"maior com {g['modelo']['maior_cluster']:,} empresas",
        f"- Ligações que a regra cortava e o modelo recuperou: {g['arestas_recuperadas']:,}",
        f"- Ligações que a regra mantinha e o modelo removeu: {g['arestas_removidas']:,}",
    ]
    with open(out("avaliacao" + SUF + ".md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
