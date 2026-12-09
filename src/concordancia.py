"""
Concordancia humano x LLM no rotulo "mesmo grupo economico?".

O conjunto de avaliacao foi rotulado pelo Gemini. Para saber quanto confiar nele,
uma pessoa rotula as cegas uma amostra (output/revisao_humana.csv, coluna
sua_resposta = sim / nao / incerto) e este script compara com o LLM.

Metricas: concordancia simples, kappa de Cohen (desconta o acaso), matriz de
confusao e a lista de discordancias para leitura.

    python -X utf8 src/concordancia.py
Saida: output/concordancia.md
"""

import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

from caminhos import out

ROTULOS = ["sim", "nao", "incerto"]
_NORMAL = {"s": "sim", "sim": "sim", "y": "sim", "n": "nao", "nao": "nao",
           "não": "nao", "i": "incerto", "incerto": "incerto", "?": "incerto"}


def main():
    rev = pd.read_csv(out("revisao_humana.csv"), sep=";", dtype=str,
                      keep_default_na=False, encoding="utf-8-sig")
    rev["humano"] = rev["sua_resposta"].str.strip().str.lower().map(_NORMAL)
    feitos = rev[rev["humano"].notna()]
    if feitos.empty:
        raise SystemExit("revisao_humana.csv ainda sem respostas (coluna sua_resposta)")

    llm = pd.read_parquet(out("pares_rotulados.parquet"),
                          columns=["par_id", "mesmo_grupo", "confianca", "motivo", "estrato"])
    df = feitos.merge(llm, on="par_id")
    conc = (df["humano"] == df["mesmo_grupo"]).mean()
    kappa = cohen_kappa_score(df["humano"], df["mesmo_grupo"], labels=ROTULOS)
    decid = df[(df["humano"] != "incerto") & (df["mesmo_grupo"] != "incerto")]
    conc_d = (decid["humano"] == decid["mesmo_grupo"]).mean() if len(decid) else float("nan")
    cm = pd.DataFrame(confusion_matrix(df["humano"], df["mesmo_grupo"], labels=ROTULOS),
                      index=[f"humano {r}" for r in ROTULOS],
                      columns=[f"LLM {r}" for r in ROTULOS])

    md = ["# Concordância humano × LLM", "",
          f"{len(df)} pares revisados às cegas.", "",
          f"- Concordância: **{conc:.0%}**",
          f"- Kappa de Cohen: **{kappa:.2f}** "
          "(>0,6 substancial · >0,8 quase perfeita)",
          f"- Concordância quando os dois decidiram (sem 'incerto'): {conc_d:.0%} "
          f"em {len(decid)} pares", "",
          "## Matriz de confusão", "", "```", cm.to_string(), "```", "",
          "## Discordâncias", ""]
    for r in df[df["humano"] != df["mesmo_grupo"]].itertuples():
        md += [f"### {r.par_id} ({r.estrato}) — humano: {r.humano}, LLM: {r.mesmo_grupo}",
               f"LLM: {r.motivo}", f"Comentário: {r.comentario or '—'}", ""]
    with open(out("concordancia.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md[:8]))


if __name__ == "__main__":
    main()
