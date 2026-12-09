"""
Constroi um grafo bipartido PESSOA FISICA <-> EMPRESA a partir de socios.SOCIOCSV,
representado como LISTA DE ADJACENCIA.

- Empresa  = CNPJ_BASICO (8 digitos, 1a coluna).        no id: "E:<cnpj>"
- Pessoa   = socio com IDENTIFICADOR_SOCIO == "2".       no id: "PF:<cpf>|<NOME>"
             A identidade usa CPF mascarado + NOME (o CPF sozinho so tem 6 digitos
             visiveis; junto com o nome vira chave estavel), entao a mesma pessoa
             em varias empresas = UM unico no.
- Aresta   = relacao societaria.

Pipeline:
  1) gerar_arestas()      -> arestas.csv  (streaming, baixa RAM)
  2) gerar_adjacencia()   -> adj_empresas.jsonl  e  adj_pessoas.jsonl

Cada linha dos .jsonl e um no com seus vizinhos:
  {"no": "E:25290157", "tipo": "empresa", "vizinhos": ["PF:...|NOME", ...]}
  {"no": "PF:***349729**|RICARDO...", "tipo": "pessoa", "vizinhos": ["E:25290157", ...]}
"""

from caminhos import dados, out
import csv
import json
import pandas as pd

from pesos import w_papel

ARQUIVO_SOCIOS = dados("socios.SOCIOCSV")
ARQUIVO_ARESTAS = out("arestas.csv")
ADJ_EMPRESAS = out("adj_empresas.jsonl")
ADJ_PESSOAS = out("adj_pessoas.jsonl")

CHUNKSIZE = 200_000

# Indices das colunas no SOCIOCSV (arquivo nao tem cabecalho)
COL_CNPJ_BASICO = 0
COL_IDENTIFICADOR = 1
COL_NOME = 2
COL_CPF_CNPJ = 3
COL_QUALIFICACAO = 4
COL_DATA_ENTRADA = 5

# Quais tipos de socio entram. "2" = pessoa fisica.
# Para incluir estrangeiros (que nao tem CPF), adicione "3".
IDENTIFICADORES_ACEITOS = {"2"}


def socio_id(cpf, nome):
    """Chave unica e estavel para a pessoa: CPF mascarado + nome normalizado."""
    cpf = (cpf or "").strip()
    nome = (nome or "").strip().upper()
    return f"PF:{cpf}|{nome}"


def gerar_arestas(arquivo_entrada=ARQUIVO_SOCIOS, arquivo_saida=ARQUIVO_ARESTAS):
    """Passada 1: varre o SOCIOCSV em chunks e grava as arestas (empresa, pessoa)."""
    leitor = pd.read_csv(
        arquivo_entrada,
        sep=";",
        encoding="latin1",
        header=None,
        dtype=str,
        keep_default_na=False,
        chunksize=CHUNKSIZE,
    )

    total = 0
    with open(arquivo_saida, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["cnpj_basico", "socio_id", "qualificacao", "peso"])
        for i, chunk in enumerate(leitor):
            pessoas = chunk[chunk[COL_IDENTIFICADOR].isin(IDENTIFICADORES_ACEITOS)]
            for row in pessoas.itertuples(index=False, name=None):
                qual = row[COL_QUALIFICACAO]
                escritor.writerow([
                    "E:" + row[COL_CNPJ_BASICO],
                    socio_id(row[COL_CPF_CNPJ], row[COL_NOME]),
                    qual,
                    w_papel(qual),
                ])
                total += 1
            print(f"  chunk {i + 1}: {total} arestas...", flush=True)

    print(f"Pronto: {total} arestas em {arquivo_saida}")
    return total


def _agrupar(arquivo_arestas, col_chave, col_vizinho, tipo, arquivo_saida):
    """Le arestas.csv e grava lista de adjacencia agrupando por col_chave."""
    adj = {}
    df = pd.read_csv(arquivo_arestas, sep=";", dtype=str, keep_default_na=False,
                     chunksize=CHUNKSIZE)
    for chunk in df:
        for chave, vizinho in zip(chunk[col_chave], chunk[col_vizinho]):
            adj.setdefault(chave, set()).add(vizinho)

    with open(arquivo_saida, "w", encoding="utf-8") as f:
        for no, vizinhos in adj.items():
            f.write(json.dumps(
                {"no": no, "tipo": tipo, "vizinhos": sorted(vizinhos)},
                ensure_ascii=False,
            ) + "\n")

    print(f"Pronto: {len(adj)} nos ({tipo}) em {arquivo_saida}")
    return len(adj)


def gerar_adjacencia(arquivo_arestas=ARQUIVO_ARESTAS):
    """Passada 2: gera as duas listas de adjacencia, uma de cada vez (poupa RAM)."""
    _agrupar(arquivo_arestas, "cnpj_basico", "socio_id", "empresa", ADJ_EMPRESAS)
    _agrupar(arquivo_arestas, "socio_id", "cnpj_basico", "pessoa", ADJ_PESSOAS)


if __name__ == "__main__":
    gerar_arestas()
    gerar_adjacencia()
