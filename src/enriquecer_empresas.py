# -*- coding: utf-8 -*-
"""
Cruza Empresas0.EMPRECSV (2,1 GB) com as empresas que entraram em algum cluster
e gera um arquivo enxuto com os dados que tornam o grafo legivel:

  empresas_info.csv :  basico ; razao ; natureza ; capital ; porte

So inclui as ~1,9M empresas clusterizadas (as isoladas nunca aparecem na busca).
Roda uma vez; o app.py carrega o resultado na memoria.
"""

from caminhos import dados, out
import csv
import glob
import os
import pandas as pd

CLUSTERS = out("clusters_empresas.csv")
# Le TODOS os arquivos de cadastro de empresas (Empresas0..9 -> *.EMPRECSV).
# Basta extrair os zips Empresas1..9 dentro de dados_brutos/ e rerodar.
EMPRESAS_GLOB = dados("*.EMPRECSV")
NATUREZAS = dados("naturezas.NATJUCSV")
SAIDA = out("empresas_info.csv")

PORTE = {"00": "Não informado", "01": "ME", "03": "EPP", "05": "Demais"}

# Colunas do Empresas (sem cabecalho)
C_BASICO, C_RAZAO, C_NATUREZA, C_CAPITAL, C_PORTE = 0, 1, 2, 4, 5


def main():
    print("carregando empresas-alvo (clusterizadas)...", flush=True)
    cl = pd.read_csv(CLUSTERS, sep=";", dtype=str, usecols=["empresa"])
    alvo = set(e[2:] if e.startswith("E:") else e for e in cl["empresa"])
    print(f"  {len(alvo):,} empresas-alvo", flush=True)

    nat = pd.read_csv(NATUREZAS, sep=";", encoding="latin1", header=None,
                      dtype=str, keep_default_na=False)
    nat_nome = dict(zip(nat[0], nat[1]))

    arquivos = sorted(glob.glob(EMPRESAS_GLOB))
    print(f"lendo {len(arquivos)} arquivo(s) de empresas: "
          f"{[os.path.basename(a) for a in arquivos]}", flush=True)

    total = 0
    with open(SAIDA, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["basico", "razao", "natureza", "capital", "porte"])
        for arq in arquivos:
            leitor = pd.read_csv(arq, sep=";", encoding="latin1", header=None,
                                 dtype=str, keep_default_na=False,
                                 chunksize=200_000)
            for ch in leitor:
                m = ch[ch[C_BASICO].isin(alvo)]
                for r in m.itertuples(index=False, name=None):
                    try:
                        cap = float(r[C_CAPITAL].replace(",", "."))
                    except ValueError:
                        cap = 0.0
                    w.writerow([
                        r[C_BASICO],
                        r[C_RAZAO],
                        nat_nome.get(r[C_NATUREZA], r[C_NATUREZA]),
                        f"{cap:.2f}",
                        PORTE.get(r[C_PORTE], r[C_PORTE]),
                    ])
                    total += 1
            print(f"  {os.path.basename(arq)} concluído — {total:,} "
                  f"empresas até agora", flush=True)

    cobertura = 100 * total / max(len(alvo), 1)
    print(f"PRONTO: {total:,} empresas em {SAIDA} "
          f"({cobertura:.1f}% das {len(alvo):,} clusterizadas)", flush=True)


if __name__ == "__main__":
    main()
