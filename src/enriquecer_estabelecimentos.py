# -*- coding: utf-8 -*-
"""
Enriquece as empresas clusterizadas com dados do arquivo Estabelecimentos da RFB:
  - NOME FANTASIA
  - CNAE principal (codigo + descricao)  -> atividade economica
  - ENDERECO (logradouro, municipio, UF) + chave de endereco normalizada

A chave de endereco (CEP + numero) habilita a VALIDACAO POR ENDERECO COMPARTILHADO:
empresas do mesmo grupo na mesma sede sao forte evidencia de operacao conjunta
(exatamente o que o edital pede em "Dados Patrimoniais e Imobiliarios").

Le todos os *.ESTABELE de dados_brutos/. Gera estabelecimentos_info.csv e
imprime, ao final, a taxa de grupos com endereco compartilhado (insight analitico).
"""

from caminhos import dados, out
import csv
import glob
import os
import re
from collections import defaultdict

import pandas as pd

CLUSTERS = out("clusters_empresas.csv")
EST_GLOB = dados("*.ESTABELE")
CNAES = dados("cnaes.CNAECSV")
MUNICIPIOS = dados("municipios.MUNICCSV")
SAIDA = out("estabelecimentos_info.csv")

# Colunas do Estabelecimentos (sem cabecalho)
C_BASICO, C_MATRIZ, C_FANTASIA, C_CNAE = 0, 3, 4, 11
C_TIPOLOG, C_LOG, C_NUM, C_COMP, C_BAIRRO, C_CEP, C_UF, C_MUN = 13, 14, 15, 16, 17, 18, 19, 20
C_DDD1, C_TEL1, C_EMAIL = 21, 22, 27   # telefone e e-mail (validação por contato comum)


def digitos(s):
    return re.sub(r"\D", "", s or "")


def main():
    cl = pd.read_csv(CLUSTERS, sep=";", dtype=str)
    alvo = set(e[2:] if e.startswith("E:") else e for e in cl["empresa"])
    cluster_de = {(e[2:] if e.startswith("E:") else e): c
                  for e, c in zip(cl["empresa"], cl["cluster"])}
    print(f"{len(alvo):,} empresas-alvo", flush=True)

    cn = pd.read_csv(CNAES, sep=";", encoding="latin1", header=None, dtype=str,
                     keep_default_na=False)
    cnae_nome = dict(zip(cn[0], cn[1]))
    mu = pd.read_csv(MUNICIPIOS, sep=";", encoding="latin1", header=None,
                     dtype=str, keep_default_na=False)
    mun_nome = dict(zip(mu[0], mu[1]))

    rec = {}  # basico -> dados (prefere a matriz)
    arquivos = sorted(glob.glob(EST_GLOB))
    print(f"lendo {len(arquivos)} arquivo(s): "
          f"{[os.path.basename(a) for a in arquivos]}", flush=True)

    for arq in arquivos:
        n = 0
        for ch in pd.read_csv(arq, sep=";", encoding="latin1", header=None,
                              dtype=str, keep_default_na=False, chunksize=300_000):
            m = ch[ch[C_BASICO].isin(alvo)]
            for r in m.itertuples(index=False, name=None):
                b = r[C_BASICO]
                matriz = r[C_MATRIZ] == "1"
                if b in rec and rec[b]["matriz"] and not matriz:
                    continue  # ja temos a matriz; ignora filial
                cep, num = digitos(r[C_CEP]), digitos(r[C_NUM])
                addr_key = f"{cep}-{num}" if cep and num else ""
                endereco = f"{r[C_TIPOLOG]} {r[C_LOG]}, {r[C_NUM]}".strip()
                if r[C_COMP]:
                    endereco += f" {r[C_COMP]}"
                if r[C_BAIRRO]:
                    endereco += f" - {r[C_BAIRRO]}"
                endereco += f", {mun_nome.get(r[C_MUN], r[C_MUN])}/{r[C_UF]}"
                tel = digitos(r[C_DDD1] + r[C_TEL1])
                email = r[C_EMAIL].strip().lower()
                rec[b] = {"fantasia": r[C_FANTASIA], "cnae": r[C_CNAE],
                          "cnae_nome": cnae_nome.get(r[C_CNAE], r[C_CNAE]),
                          "endereco": endereco, "addr_key": addr_key,
                          "telefone": tel, "email": email, "matriz": matriz}
            n += len(ch)
        print(f"  {os.path.basename(arq)}: {len(rec):,} empresas encontradas", flush=True)

    with open(SAIDA, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["basico", "fantasia", "cnae", "cnae_nome", "endereco",
                    "addr_key", "telefone", "email"])
        for b, d in rec.items():
            w.writerow([b, d["fantasia"], d["cnae"], d["cnae_nome"],
                        d["endereco"], d["addr_key"], d["telefone"], d["email"]])

    cobertura = 100 * len(rec) / max(len(alvo), 1)
    print(f"PRONTO: {len(rec):,} empresas em {SAIDA} ({cobertura:.1f}% das "
          f"clusterizadas)", flush=True)

    # ---- INSIGHT: grupos com endereco compartilhado (validacao) ----
    grupo_addrs = defaultdict(list)
    for b, d in rec.items():
        if d["addr_key"]:
            grupo_addrs[cluster_de[b]].append(d["addr_key"])
    grupos_multi = comp = 0
    for c, addrs in grupo_addrs.items():
        if len(addrs) >= 2:
            grupos_multi += 1
            if len(addrs) != len(set(addrs)):   # algum endereco repetido
                comp += 1
    if grupos_multi:
        print(f"INSIGHT: {comp:,} de {grupos_multi:,} grupos (com >=2 empresas "
              f"geolocalizadas) tem endereco compartilhado = {100*comp/grupos_multi:.1f}% "
              f"confirmados por sede comum.", flush=True)


if __name__ == "__main__":
    main()
