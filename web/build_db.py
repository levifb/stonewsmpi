# -*- coding: utf-8 -*-
"""
Converte os CSV do pipeline (output/, ~690 MB) num SQLite unico para a versao web.

  python web/build_db.py            -> web/grupos.db

Por que: o app.py local carrega tudo em dicionarios (2,8 GB de RAM, ~3 min de
startup). Em SQLite o mesmo dado vira consulta por indice: ~50 MB de RAM e
startup imediato — cabe em hospedagem gratuita SEM amostrar o dataset.

De onde vem a economia (medido, nao estimado):
  - cnae_nome  : 1.229 valores distintos repetidos 2M vezes  -> tabela de lookup
  - natureza   :    32 valores distintos                     -> tabela de lookup
  - porte      :     3 valores distintos                     -> tabela de lookup
  - endereco   : 1,1M distintos em 2M linhas                 -> deduplicado
  - basico     : "E:25296033" (10 chars) -> INTEGER
  - telefone/e-mail: REMOVIDOS de proposito (dado pessoal; ver README)

Nenhuma empresa e descartada: as 2.051.201 continuam buscaveis.
"""

import os
import csv
import sys
import sqlite3
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
OUT = os.path.join(RAIZ, "output")
DB = os.path.join(AQUI, "grupos.db")

CLUSTERS = os.path.join(OUT, "clusters_empresas.csv")
GRAFO = os.path.join(OUT, "grafo_empresas.csv")
EMPRESAS = os.path.join(OUT, "empresas_info.csv")
ESTAB = os.path.join(OUT, "estabelecimentos_info.csv")

csv.field_size_limit(10 ** 7)


def log(msg):
    print(msg, flush=True)


def linhas(path):
    """Itera um CSV ';' como dicts, tolerando bytes invalidos."""
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            yield row


class Lookup:
    """Tabela de dominio: string -> id pequeno. E a economia principal."""

    def __init__(self):
        self.ids = {}

    def id(self, valor):
        if not valor:
            return None
        v = self.ids.get(valor)
        if v is None:
            v = len(self.ids) + 1
            self.ids[valor] = v
        return v

    def rows(self):
        return [(i, v) for v, i in self.ids.items()]


def criar_schema(cx):
    cx.executescript("""
    DROP TABLE IF EXISTS meta;
    DROP TABLE IF EXISTS natureza;
    DROP TABLE IF EXISTS porte;
    DROP TABLE IF EXISTS cnae;
    DROP TABLE IF EXISTS addr;
    DROP TABLE IF EXISTS empresa;
    DROP TABLE IF EXISTS aresta;
    DROP TABLE IF EXISTS cluster;

    CREATE TABLE meta     (k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE natureza (id INTEGER PRIMARY KEY, nome TEXT);
    CREATE TABLE porte    (id INTEGER PRIMARY KEY, nome TEXT);
    CREATE TABLE cnae     (id INTEGER PRIMARY KEY, nome TEXT);

    -- endereco deduplicado. `n` = frequencia NACIONAL da chave: e o que
    -- distingue "mesma sede real" de "escritorio de contador/virtual".
    CREATE TABLE addr (
        id       INTEGER PRIMARY KEY,
        chave    TEXT,      -- '' quando a origem nao tinha addr_key (8,8% dos casos)
        endereco TEXT,
        n        INTEGER
    );

    CREATE TABLE cluster (id INTEGER PRIMARY KEY, tamanho INTEGER);

    CREATE TABLE aresta (
        cluster INTEGER NOT NULL,
        a       INTEGER NOT NULL,
        b       INTEGER NOT NULL,
        peso    REAL    NOT NULL
    );
    """)


def etapa_clusters(cx):
    """basico -> cluster. Retorna o mapa (usado para filtrar arestas)."""
    log("[1/5] clusters...")
    cx.execute("CREATE TABLE t_cluster (basico INTEGER PRIMARY KEY, cluster INTEGER)")
    mapa = {}
    tam = {}
    lote = []
    for row in linhas(CLUSTERS):
        b = int(row["empresa"][2:])          # "E:25296033" -> 25296033
        c = int(row["cluster"])
        mapa[b] = c
        tam[c] = tam.get(c, 0) + 1
        lote.append((b, c))
        if len(lote) >= 200_000:
            cx.executemany("INSERT INTO t_cluster VALUES (?,?)", lote)
            lote.clear()
    cx.executemany("INSERT INTO t_cluster VALUES (?,?)", lote)
    cx.executemany("INSERT INTO cluster VALUES (?,?)", list(tam.items()))
    log(f"      {len(mapa):,} empresas em {len(tam):,} grupos")
    return mapa


def etapa_arestas(cx, mapa):
    """Só arestas INTRA-cluster (é o que o app usa) + grau ponderado."""
    log("[2/5] arestas...")
    forca = defaultdict(float)
    lote = []
    total = 0
    for row in linhas(GRAFO):
        a = int(row["empresa_a"][2:])
        b = int(row["empresa_b"][2:])
        ca = mapa.get(a)
        if ca is None or ca != mapa.get(b):
            continue                          # aresta entre grupos: o app ignora
        w = float(row["peso"])
        forca[a] += w
        forca[b] += w
        lote.append((ca, a, b, w))
        total += 1
        if len(lote) >= 200_000:
            cx.executemany("INSERT INTO aresta VALUES (?,?,?,?)", lote)
            lote.clear()
    cx.executemany("INSERT INTO aresta VALUES (?,?,?,?)", lote)

    cx.execute("CREATE TABLE t_forca (basico INTEGER PRIMARY KEY, forca REAL)")
    cx.executemany("INSERT INTO t_forca VALUES (?,?)", list(forca.items()))
    log(f"      {total:,} arestas intra-grupo")


def etapa_empresas(cx):
    log("[3/5] razao social / natureza / capital / porte...")
    nat, por = Lookup(), Lookup()
    cx.execute("""CREATE TABLE t_info (basico INTEGER PRIMARY KEY, razao TEXT,
                  natureza_id INTEGER, capital REAL, porte_id INTEGER)""")
    lote = []
    n = 0
    for row in linhas(EMPRESAS):
        try:
            b = int(row["basico"])
        except (ValueError, TypeError):
            continue
        try:
            cap = float(row["capital"])
        except (ValueError, TypeError):
            cap = 0.0
        lote.append((b, row["razao"], nat.id(row["natureza"]), cap,
                     por.id(row["porte"])))
        n += 1
        if len(lote) >= 200_000:
            cx.executemany("INSERT OR IGNORE INTO t_info VALUES (?,?,?,?,?)", lote)
            lote.clear()
    cx.executemany("INSERT OR IGNORE INTO t_info VALUES (?,?,?,?,?)", lote)
    cx.executemany("INSERT INTO natureza VALUES (?,?)", nat.rows())
    cx.executemany("INSERT INTO porte VALUES (?,?)", por.rows())
    log(f"      {n:,} empresas · {len(nat.ids)} naturezas · {len(por.ids)} portes")


def etapa_estabelecimentos(cx):
    """Duas passadas: 1) frequencia nacional de cada endereco  2) grava.

    A contagem TEM de ser nacional (sobre o arquivo inteiro), porque e ela que
    define endereco-servico — mesmo criterio do app.py original.
    """
    log("[4/5] estabelecimentos — passada 1/2 (frequencia de endereco)...")
    freq = defaultdict(int)
    for row in linhas(ESTAB):
        k = row["addr_key"]
        if k:
            freq[k] += 1
    log(f"      {len(freq):,} enderecos distintos")

    log("[4/5] estabelecimentos — passada 2/2 (gravando)...")
    cnae = Lookup()
    addr_id = {}          # addr_key  -> id   (dedupe por chave)
    addr_txt = {}         # endereco  -> id   (dedupe dos que nao tem chave)
    addr_rows = []
    cx.execute("""CREATE TABLE t_estab (basico INTEGER PRIMARY KEY, fantasia TEXT,
                  cnae_id INTEGER, addr_id INTEGER)""")
    lote = []
    n = 0
    for row in linhas(ESTAB):
        try:
            b = int(row["basico"])
        except (ValueError, TypeError):
            continue
        k, end = row["addr_key"], row["endereco"]
        aid = None
        if k:
            aid = addr_id.get(k)
            if aid is None:
                aid = len(addr_rows) + 1
                addr_id[k] = aid
                addr_rows.append((aid, k, end, freq[k]))
        elif end:
            # sem chave: ainda deduplica pelo texto, mas chave='' impede que
            # entre na validacao de "mesma sede" (igual ao app.py original).
            aid = addr_txt.get(end)
            if aid is None:
                aid = len(addr_rows) + 1
                addr_txt[end] = aid
                addr_rows.append((aid, "", end, 0))
        lote.append((b, row["fantasia"], cnae.id(row["cnae_nome"]), aid))
        n += 1
        if len(lote) >= 200_000:
            cx.executemany("INSERT OR IGNORE INTO t_estab VALUES (?,?,?,?)", lote)
            lote.clear()
    cx.executemany("INSERT OR IGNORE INTO t_estab VALUES (?,?,?,?)", lote)
    cx.executemany("INSERT INTO addr VALUES (?,?,?,?)", addr_rows)
    cx.executemany("INSERT INTO cnae VALUES (?,?)", cnae.rows())
    log(f"      {n:,} estabelecimentos · {len(addr_rows):,} enderecos · "
        f"{len(cnae.ids)} CNAEs")


def etapa_juntar(cx):
    """Junta os staging num unico `empresa`. Join por INTEGER PRIMARY KEY."""
    log("[5/5] juntando + indexando...")
    cx.executescript("""
    CREATE TABLE empresa AS
    SELECT  c.basico              AS basico,
            c.cluster             AS cluster,
            COALESCE(f.forca, 0)  AS forca,
            i.razao               AS razao,
            i.natureza_id         AS natureza_id,
            i.capital             AS capital,
            i.porte_id            AS porte_id,
            e.fantasia            AS fantasia,
            e.cnae_id             AS cnae_id,
            e.addr_id             AS addr_id
    FROM t_cluster c
    LEFT JOIN t_forca f ON f.basico = c.basico
    LEFT JOIN t_info  i ON i.basico = c.basico
    LEFT JOIN t_estab e ON e.basico = c.basico;

    DROP TABLE t_cluster;
    DROP TABLE t_forca;
    DROP TABLE t_info;
    DROP TABLE t_estab;

    CREATE UNIQUE INDEX ix_empresa_basico  ON empresa(basico);
    CREATE INDEX        ix_empresa_cluster ON empresa(cluster);
    CREATE INDEX        ix_aresta_cluster  ON aresta(cluster);
    """)


def main():
    for p in (CLUSTERS, GRAFO, EMPRESAS, ESTAB):
        if not os.path.exists(p):
            sys.exit(f"ERRO: falta {p}\nRode o pipeline (ver README) antes.")

    if os.path.exists(DB):
        os.remove(DB)

    cx = sqlite3.connect(DB)
    # build offline: sem journal e sem fsync -> varias vezes mais rapido.
    cx.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; "
                     "PRAGMA cache_size=-200000; PRAGMA temp_store=MEMORY;")
    criar_schema(cx)

    mapa = etapa_clusters(cx)
    etapa_arestas(cx, mapa)
    del mapa
    etapa_empresas(cx)
    etapa_estabelecimentos(cx)
    etapa_juntar(cx)

    n_emp = cx.execute("SELECT COUNT(*) FROM empresa").fetchone()[0]
    n_grp = cx.execute("SELECT COUNT(*) FROM cluster").fetchone()[0]
    cx.executemany("INSERT INTO meta VALUES (?,?)",
                   [("empresas", str(n_emp)), ("grupos", str(n_grp)),
                    ("fonte", "Receita Federal — Dados Publicos CNPJ"),
                    ("contatos", "removidos (telefone/e-mail)")])
    cx.commit()

    log("compactando (VACUUM)...")
    cx.execute("VACUUM")
    cx.execute("ANALYZE")
    cx.commit()
    cx.close()

    mb = os.path.getsize(DB) / 1e6
    log(f"\nPRONTO: {DB}")
    log(f"  {n_emp:,} empresas · {n_grp:,} grupos · {mb:,.0f} MB")


if __name__ == "__main__":
    main()
