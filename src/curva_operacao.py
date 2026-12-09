"""
Curva precisao x recall da CLUSTERIZACAO: regra manual vs modelo de arestas.

Um ponto de operacao so (corte 0,10 / limiar 0,5) e' arbitrario. Aqui cada metodo
varre o seu botao de dureza e roda o Louvain em cada ponto:

  regra  : MIN_PESO_ARESTA em {0.1, 0.3, 0.5, 0.7, 1.0, 1.5}   (peso_atual)
  modelo : LIMIAR em {0.3, 0.5, 0.6, 0.7, 0.8, 0.9}            (P(mesmo grupo))

e duas variantes de COMO o modelo entra no Louvain (o peso p fica espremido em
[limiar, 1] e todas as arestas fortes ficam iguais, enquanto o peso manual vai de
0,1 a 170 e diz ao Louvain "quao forte"):

  hibrido: o modelo decide QUAIS arestas ficam; o peso continua o peso_atual
  logit  : peso = log(p / (1 - p)), que espalha as arestas de alta confianca

O modelo continua fora da amostra: em cada fold do GroupKFold ele treina sem os
pares do fold, e o fold so e' medido no Louvain feito com essas previsoes.

Saida: output/curva_operacao.json e viz/avaliacao_fig/curva_operacao.png
"""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

import modelo_arestas as ma  # noqa: E402
from caminhos import out, viz  # noqa: E402

CORTES_REGRA = [0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0]
LIMIARES = [0.3, 0.5, 0.6, 0.7, 0.8, 0.9]
VARIANTES = {
    "modelo": lambda p, peso: p,
    "hibrido": lambda p, peso: peso,
    "logit": lambda p, peso: np.log(np.clip(p, 1e-4, 1 - 1e-4) / np.clip(1 - p, 1e-4, 1)),
}


def main():
    todos = pd.read_parquet(out("pares_features.parquet"))
    rot = pd.read_parquet(out("pares_rotulados.parquet"))
    rot = rot[rot["mesmo_grupo"] != "incerto"].reset_index(drop=True)
    y = (rot["mesmo_grupo"] == "sim").to_numpy()
    w = rot["peso_amostral"].to_numpy()
    dif = rot["estrato"].isin(ma.DIFICEIS).to_numpy()
    A, B = todos["a"].to_numpy(), todos["b"].to_numpy()
    peso = todos["peso_atual"].to_numpy()

    def pontuar(pred):
        return {"todos": ma.metricas(y, pred, w),
                "dificeis": ma.metricas(y[dif], pred[dif], w[dif])}

    res = {"regra": [], **{v: [] for v in VARIANTES}}
    for c in CORTES_REGRA:
        m = peso >= c
        memb = ma.louvain(A[m], B[m], peso[m])
        pred = ma.mesmo_cluster(memb, rot["a"], rot["b"])
        res["regra"].append({"corte": c, "arestas": int(m.sum()), **pontuar(pred)})
        ma._log(f"regra corte {c}: {res['regra'][-1]['todos']}")

    folds = list(GroupKFold(n_splits=ma.K).split(rot, y, rot["cluster_a"]))
    preds = {(v, t): np.zeros(len(rot), bool) for v in VARIANTES for t in LIMIARES}
    for k, (tr, te) in enumerate(folds, 1):
        clf = ma.modelo().fit(rot.loc[tr, ma.FEATURES], y[tr], sample_weight=w[tr])
        p = clf.predict_proba(todos[ma.FEATURES])[:, 1]
        for v, peso_de in VARIANTES.items():
            pv = peso_de(p, peso)
            for t in LIMIARES:
                keep = p >= t
                # o logit fica <= 0 para p <= 0,5; o Louvain exige peso positivo
                wv = np.maximum(pv[keep], 1e-3)
                memb = ma.louvain(A[keep], B[keep], wv)
                preds[(v, t)][te] = ma.mesmo_cluster(memb, rot.loc[te, "a"], rot.loc[te, "b"])
        ma._log(f"fold {k}/{ma.K}")
    for v in VARIANTES:
        for t in LIMIARES:
            res[v].append({"limiar": t, **pontuar(preds[(v, t)])})
            ma._log(f"{v} limiar {t}: {res[v][-1]['todos']}")

    with open(out("curva_operacao.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    grafico(res)


def grafico(res):
    os.makedirs(viz("avaliacao_fig"), exist_ok=True)
    fig, eixos = plt.subplots(1, 2, figsize=(11, 4.6))
    series = [("Regra manual (varia o corte no peso)", res["regra"], "corte", "#6b7280", True),
              ("Modelo: peso = p", res["modelo"], "limiar", "#1f6fb2", False),
              ("Híbrido: modelo filtra, peso manual", res["hibrido"], "limiar", "#d1762b", False),
              ("Modelo: peso = logit(p)", res["logit"], "limiar", "#3a9d5d", False)]
    for ax, chave, titulo in [(eixos[0], "todos", "Todos os pares"),
                              (eixos[1], "dificeis", "Só os casos difíceis")]:
        for nome, pontos, rot_ponto, cor, rotular in series:
            r = [p[chave]["recall"] for p in pontos]
            pr = [p[chave]["precisao"] for p in pontos]
            ax.plot(r, pr, "-o", color=cor, label=nome, lw=2 if rotular else 1.5,
                    ms=5 if rotular else 3.5, alpha=1 if rotular else 0.85)
            if rotular:
                for p, x, yy in zip(pontos, r, pr):
                    if x >= 0.6:
                        ax.annotate(f"{p[rot_ponto]:g}", (x, yy), textcoords="offset points",
                                    xytext=(-14, 5), fontsize=8, color=cor)
        hoje = res["regra"][0][chave]
        ax.scatter([hoje["recall"]], [hoje["precisao"]], s=170, marker="*", color="#c62828",
                   zorder=5, label="Hoje (corte 0,1)")
        ax.set_xlim(0.6, 1.0)
        ax.set_title(titulo)
        ax.set_xlabel("Recall: pares do mesmo grupo que ficaram juntos")
        ax.set_ylabel("Precisão: pares juntos que são do mesmo grupo")
        ax.grid(alpha=0.3)
    eixos[0].legend(loc="lower left", fontsize=8.5)
    fig.suptitle("Clusterização: precisão × recall ao variar a dureza do corte "
                 "(validação cruzada, 1.266 pares rotulados)")
    fig.tight_layout()
    fig.savefig(viz("avaliacao_fig/curva_operacao.png"), dpi=150)


if __name__ == "__main__":
    import sys
    if "--so-grafico" in sys.argv:
        with open(out("curva_operacao.json"), encoding="utf-8") as f:
            grafico(json.load(f))
    else:
        main()
