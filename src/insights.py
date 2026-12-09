# -*- coding: utf-8 -*-
"""
Insights Analíticos (deliverable do edital): relatório de padrões detectados.
  1. Hubs de risco (pessoas, endereços, empresas controladoras)
  2. Setores com alta concentração de conglomerados
  3. Tipologias de redes de fachada / ocultação patrimonial

Gera figuras em insights_fig/ e escreve relatorio_insights.md.
Rode com o app.py PARADO (usa bastante RAM).
"""

from caminhos import out, viz
import os
import collections
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CLUSTERS = out("clusters_empresas.csv")
EMPRESAS = out("empresas_info.csv")
ESTAB = out("estabelecimentos_info.csv")
GRAFO = out("grafo_empresas.csv")
ARESTAS = out("arestas.csv")
FIGDIR = viz("insights_fig")
SAIDA = out("relatorio_insights.md")

ADDR_CAP = 20          # endereços com mais que isso = serviço/virtual (não-residencial real)
GRUPO_GRANDE = 50      # "conglomerado": grupo com >= este nº de empresas
TIP_MIN = 5            # tamanho mínimo de grupo p/ tipologias de rede
CAP_BAIXO = 10_000.0   # capital social "simbólico/baixo" (R$)

os.makedirs(FIGDIR, exist_ok=True)


def fmt(n):
    return f"{n:,}".replace(",", ".")


def brl(v):
    s = f"{v:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def tabela_md(headers, rows):
    out = "| " + " | ".join(headers) + " |\n"
    out += "| " + " | ".join("---" for _ in headers) + " |\n"
    for r in rows:
        out += "| " + " | ".join(str(x) for x in r) + " |\n"
    return out + "\n"


# ====================================================================== CARGA
print("Carregando dados...", flush=True)
cl = pd.read_csv(CLUSTERS, sep=";", dtype=str)
cl["basico"] = cl["empresa"].str.slice(2)
cl["tam"] = cl["tamanho_cluster"].astype(int)
basico2cluster = dict(zip(cl["basico"], cl["cluster"]))
cluster2tam = dict(zip(cl["cluster"], cl["tam"]))

emp = pd.read_csv(EMPRESAS, sep=";", dtype=str, keep_default_na=False,
                  usecols=["basico", "razao", "natureza", "capital"])
emp["capital"] = pd.to_numeric(emp["capital"], errors="coerce").fillna(0.0)
razao = dict(zip(emp["basico"], emp["razao"]))

est = pd.read_csv(ESTAB, sep=";", dtype=str, keep_default_na=False,
                  usecols=["basico", "cnae_nome", "endereco", "addr_key"])
endereco = dict(zip(est["basico"], est["endereco"]))

# frequência nacional de cada endereço (p/ excluir serviço/virtual)
addr_freq = collections.Counter(a for a in est["addr_key"] if a)

# master: uma linha por empresa com cluster + capital + natureza + cnae + addr
master = cl[["basico", "cluster", "tam"]].merge(
    emp[["basico", "natureza", "capital"]], on="basico", how="left").merge(
    est[["basico", "cnae_nome", "addr_key"]], on="basico", how="left")
master["natureza"] = master["natureza"].fillna("")
master["cnae_nome"] = master["cnae_nome"].fillna("")
master["addr_key"] = master["addr_key"].fillna("")
master["capital"] = master["capital"].fillna(0.0)
print(f"  master: {len(master):,} empresas", flush=True)


def eh_holding(natureza, cnae):
    s = (natureza + " " + cnae).lower()
    return ("holding" in s or "particip" in s)


master["holding"] = [eh_holding(n, c) for n, c in zip(master["natureza"], master["cnae_nome"])]

secoes = []   # (titulo, texto markdown)
deck = {}     # numeros-headline p/ o slide do deck


# ============================================================ MÓDULO 1: HUBS
print("Módulo 1: hubs de risco...", flush=True)

# --- 1a. Pessoas-hub: nº de empresas e de grupos distintos por sócio ---
cont_pessoa = collections.Counter()
for ch in pd.read_csv(ARESTAS, sep=";", dtype=str, keep_default_na=False,
                      usecols=["socio_id"], chunksize=1_000_000):
    cont_pessoa.update(ch["socio_id"].values)
top_pessoas = [p for p, _ in cont_pessoa.most_common(60)]
top_set = set(top_pessoas)

pessoa_grupos = collections.defaultdict(set)
pessoa_qual = collections.defaultdict(collections.Counter)
for ch in pd.read_csv(ARESTAS, sep=";", dtype=str, keep_default_na=False,
                      usecols=["cnpj_basico", "socio_id", "qualificacao"],
                      chunksize=1_000_000):
    m = ch[ch["socio_id"].isin(top_set)]
    for b, s, q in zip(m["cnpj_basico"], m["socio_id"], m["qualificacao"]):
        pessoa_grupos[s].add(basico2cluster.get(b[2:]))
        pessoa_qual[s][q] += 1

n_laranja = sum(1 for p, n in cont_pessoa.items() if n >= 50)
max_pessoa = cont_pessoa.most_common(1)[0]
deck["pessoa_max"] = max_pessoa[1]
deck["pessoa_laranja"] = n_laranja

rows = []
for p in top_pessoas:
    nome = (p.split("|", 1)[1] if "|" in p else p).strip()
    if not nome:
        continue
    rows.append([nome[:34], fmt(cont_pessoa[p]), fmt(len(pessoa_grupos[p]))])
    if len(rows) >= 20:
        break
tab_pessoas = tabela_md(["Pessoa", "Nº empresas", "Nº grupos distintos"], rows)

# --- 1b. Endereços-hub ---
top_addr = addr_freq.most_common(40)
addr_grupos = collections.defaultdict(set)
top_addr_keys = set(k for k, _ in top_addr)
for b, a in zip(est["basico"], est["addr_key"]):
    if a in top_addr_keys:
        addr_grupos[a].add(basico2cluster.get(b))
# endereço legível: pega o de alguma empresa nesse addr_key
addr2end = {}
for b, a in zip(est["basico"], est["addr_key"]):
    if a in top_addr_keys and a not in addr2end:
        addr2end[a] = endereco.get(b, a)
rows = []
for a, n in top_addr[:20]:
    rows.append([addr2end.get(a, a)[:48], fmt(n), fmt(len(addr_grupos[a]))])
tab_addr = tabela_md(["Endereço", "Nº empresas", "Nº grupos distintos"], rows)
deck["addr_max"] = top_addr[0][1]
deck["addr_servico"] = sum(1 for _, n in addr_freq.items() if n > ADDR_CAP)

# --- 1c. Empresas controladoras (grau ponderado) ---
forca = collections.Counter()
for ch in pd.read_csv(GRAFO, sep=";", chunksize=1_000_000):
    for a, b, w in zip(ch["empresa_a"], ch["empresa_b"], ch["peso"]):
        w = float(w)
        forca[a[2:]] += w
        forca[b[2:]] += w
rows = []
for b, f in forca.most_common(20):
    cid = basico2cluster.get(b, "")
    rows.append([razao.get(b, b)[:40], f"{f:.1f}", fmt(cluster2tam.get(cid, 0))])
tab_ctrl = tabela_md(["Empresa (controladora central)", "Grau ponderado", "Tam. do grupo"], rows)

texto = (
    "Hubs são nós que conectam muitas empresas — frequentemente o ponto de risco "
    "(laranjas, sócios profissionais, escritórios-serviço) ou de controle (holdings).\n\n"
    f"**Pessoas-hub.** {fmt(n_laranja)} pessoas são sócias de **50+ empresas**; a maior "
    f"está em **{fmt(max_pessoa[1])} empresas**. Quando uma pessoa é sócia de empresas "
    "espalhadas por muitos grupos distintos, é forte indício de sócio profissional / "
    "laranja (a base de uma rede tipo *estrela* — ver Tipologia T3).\n\n"
    + tab_pessoas +
    "**Endereços-hub.** Poucos endereços concentram milhares de empresas — escritórios "
    f"de contabilidade / endereços virtuais. {fmt(deck['addr_servico'])} endereços têm "
    f"mais de {ADDR_CAP} empresas; o maior reúne **{fmt(top_addr[0][1])}**. Esses são "
    "excluídos da validação por sede comum (senão colariam empresas sem relação).\n\n"
    + tab_addr +
    "**Empresas controladoras.** As empresas com maior grau ponderado são o núcleo de "
    "controle dos grupos — tipicamente holdings.\n\n"
    + tab_ctrl
)
secoes.append(("1. Hubs de risco", texto))


# ====================================== MÓDULO 2: CONCENTRAÇÃO SETORIAL
print("Módulo 2: concentração setorial...", flush=True)
sec = master[master["cnae_nome"] != ""].copy()
linhas = []
for cnae, g in sec.groupby("cnae_nome"):
    n = len(g)
    if n < 200:
        continue
    n_grupos = g["cluster"].nunique()
    em_grandes = (g["tam"] >= GRUPO_GRANDE).sum()
    share = 100.0 * em_grandes / n
    fr = g["cluster"].value_counts(normalize=True).values
    hhi = float((fr ** 2).sum())
    linhas.append((cnae, n, n_grupos, share, hhi))

conc = pd.DataFrame(linhas, columns=["cnae", "n", "n_grupos", "share_grandes", "hhi"])
conc_op = conc[~conc["cnae"].str.lower().str.contains("holding|particip")]

top_conc = conc.sort_values("share_grandes", ascending=False).head(15)
rows = [[c[:46], fmt(n), fmt(ng), f"{s:.1f}%"]
        for c, n, ng, s, h in top_conc[["cnae", "n", "n_grupos", "share_grandes", "hhi"]].itertuples(index=False, name=None)]
tab_conc = tabela_md(["Setor (CNAE)", "Empresas", "Nº grupos", "% em grupos grandes"], rows)

top_hhi = conc.sort_values("hhi", ascending=False).head(12)
rows = [[c[:46], fmt(n), f"{h:.3f}", f"{s:.1f}%"]
        for c, n, ng, s, h in top_hhi[["cnae", "n", "n_grupos", "share_grandes", "hhi"]].itertuples(index=False, name=None)]
tab_hhi = tabela_md(["Setor (CNAE)", "Empresas", "HHI", "% em grupos grandes"], rows)

deck["setor_top"] = top_conc.iloc[0]["cnae"][:34]
deck["setor_share"] = top_conc.iloc[0]["share_grandes"]

texto = (
    f"Para cada setor (CNAE) medimos (a) a fração de empresas em **grupos grandes** "
    f"(≥ {GRUPO_GRANDE} empresas) e (b) o **HHI** (soma dos quadrados das fatias de cada "
    "grupo no setor; perto de 1 = um único grupo domina).\n\n"
    "Os setores mais dominados por conglomerados são **intensivos em capital / "
    "regulados** — petróleo e gás, hospitalar, energia, construção pesada — onde as "
    "altas barreiras de entrada concentram o mercado em poucos grupos:\n\n"
    + tab_conc +
    "Pelo HHI (concentração num **único** grupo), o destaque é a **extração de petróleo "
    "e gás**, praticamente controlada por um só grupo:\n\n"
    + tab_hhi
)
secoes.append(("2. Setores com alta concentração de conglomerados", texto))


# ====================================== MÓDULO 3: TIPOLOGIAS
print("Módulo 3: tipologias...", flush=True)
grandes = master[master["tam"] >= TIP_MIN]
t1 = t2 = t4 = 0
ex1, ex2, ex4 = [], [], []
for cid, g in grandes.groupby("cluster"):
    n = len(g)
    # T1: sede comum (endereço real, não-serviço) + capital baixo
    addrs = collections.Counter(a for a in g["addr_key"]
                                if a and addr_freq.get(a, 0) <= ADDR_CAP)
    if addrs:
        a_top, a_n = addrs.most_common(1)[0]
        if a_n >= 5 and g["capital"].median() < CAP_BAIXO:
            t1 += 1
            if len(ex1) < 6:
                amostra = razao.get(g.iloc[0]["basico"], "")[:30]
                ex1.append([cid, fmt(n), fmt(a_n), endereco.get(
                    g[g["addr_key"] == a_top].iloc[0]["basico"], a_top)[:40]])
    # T2: holding-pesada
    fr_hold = g["holding"].mean()
    if fr_hold >= 0.6:
        t2 += 1
        if len(ex2) < 6:
            ex2.append([cid, fmt(n), f"{100*fr_hold:.0f}%",
                        razao.get(g.iloc[0]["basico"], "")[:34]])
    # T4: fragmentação (mesmo CNAE em muitas empresas + capital baixo)
    cn = g[g["cnae_nome"] != ""]["cnae_nome"]
    if len(cn):
        c_top, c_n = collections.Counter(cn).most_common(1)[0]
        if c_n >= 5 and g["capital"].median() < CAP_BAIXO:
            t4 += 1
            if len(ex4) < 6:
                ex4.append([cid, fmt(n), fmt(c_n), c_top[:36]])

deck["t1"], deck["t2"], deck["t4"] = t1, t2, t4
texto = (
    f"Detectores aplicados aos {fmt(len(grandes['cluster'].unique()))} grupos com ≥ "
    f"{TIP_MIN} empresas. Cada um sinaliza um padrão suspeito (não é prova — é "
    "priorização para investigação).\n\n"
    f"**T1 — Sede comum + capital simbólico** ({fmt(t1)} grupos). ≥5 empresas do grupo "
    f"no MESMO endereço real (excluídos escritórios-serviço) e capital mediano abaixo de "
    f"{brl(CAP_BAIXO)}. Operação concentrada numa sede com capital irrisório.\n\n"
    + tabela_md(["Grupo", "Empresas", "Na mesma sede", "Endereço"], ex1) +
    f"**T2 — Holding-pesada / só participações** ({fmt(t2)} grupos). ≥60% das empresas "
    "do grupo são holdings/participações — estrutura típica de blindagem/ocultação "
    "patrimonial, pouca atividade operacional.\n\n"
    + tabela_md(["Grupo", "Empresas", "% holding", "Exemplo"], ex2) +
    f"**T3 — Estrela de laranja.** Grupos centrados numa única pessoa sócia de muitas "
    "empresas (ver Hubs de risco, Módulo 1): as pessoas no topo daquela tabela são o "
    "centro de redes-estrela.\n\n"
    f"**T4 — Fragmentação / structuring** ({fmt(t4)} grupos). ≥5 empresas do grupo no "
    "MESMO CNAE com capital baixo — fatiamento de uma operação entre vários CNPJs.\n\n"
    + tabela_md(["Grupo", "Empresas", "Mesmo CNAE", "Atividade"], ex4)
)
secoes.append(("3. Tipologias de redes de fachada / ocultação patrimonial", texto))


# ====================================================================== FIGURAS
print("Gerando figuras...", flush=True)
plt.rcParams.update({"figure.dpi": 110, "font.size": 9})

# F1: distribuição de tamanho de grupo (log-log)
tam_counts = collections.Counter(cluster2tam.values())
xs = sorted(tam_counts)
ys = [tam_counts[x] for x in xs]
plt.figure(figsize=(5, 3.4))
plt.loglog(xs, ys, ".", color="#1f8a4b")
plt.xlabel("Tamanho do grupo (nº de empresas)"); plt.ylabel("Nº de grupos")
plt.title("Distribuição de tamanho dos grupos (log-log)")
plt.tight_layout(); plt.savefig(f"{FIGDIR}/dist_tamanho.png"); plt.close()

# F2: top setores operacionais por concentração
top12 = conc_op.sort_values("share_grandes", ascending=False).head(12).iloc[::-1]
plt.figure(figsize=(6.6, 3.8))
plt.barh([c[:40] for c in top12["cnae"]], top12["share_grandes"], color="#1fbf6e")
plt.xlabel("% das empresas do setor em grupos grandes")
plt.title("Setores operacionais com maior concentração de conglomerados")
plt.tight_layout(); plt.savefig(f"{FIGDIR}/setores.png"); plt.close()

# F3: distribuição de grau das pessoas (quantas empresas por sócio)
graus = np.array(list(cont_pessoa.values()))
plt.figure(figsize=(5, 3.4))
plt.hist(graus[graus >= 2], bins=np.logspace(0.3, np.log10(graus.max()), 40),
         color="#2e75b6")
plt.xscale("log"); plt.yscale("log")
plt.xlabel("Nº de empresas por pessoa"); plt.ylabel("Nº de pessoas")
plt.title("Concentração de vínculos por pessoa (cauda = hubs)")
plt.tight_layout(); plt.savefig(f"{FIGDIR}/pessoas.png"); plt.close()

# F4: endereços por nº de empresas (top 15)
ta = addr_freq.most_common(15)[::-1]
plt.figure(figsize=(6.4, 3.8))
plt.barh([addr2end.get(k, k)[:34] if k in addr2end else k[:34] for k, _ in ta],
         [n for _, n in ta], color="#e8a13a")
plt.xlabel("Nº de empresas no endereço")
plt.title("Endereços-hub (escritórios/virtuais)")
plt.tight_layout(); plt.savefig(f"{FIGDIR}/enderecos.png"); plt.close()


# ====================================================================== RELATÓRIO
print("Escrevendo relatório...", flush=True)
with open(SAIDA, "w", encoding="utf-8") as f:
    f.write("# Relatório de Insights Analíticos\n")
    f.write("### Detecção de padrões na rede societária — grupos econômicos\n\n")
    f.write("Análise sobre a amostra Socios0 da Receita Federal: "
            f"**{fmt(len(master))} empresas** em **{fmt(len(cluster2tam))} grupos**. "
            "Cobre os três itens de *Insights Analíticos* do edital: hubs de risco, "
            "concentração setorial e tipologias de fachada.\n\n")
    f.write("![dist](../viz/insights_fig/dist_tamanho.png)\n\n")
    for titulo, texto in secoes:
        f.write(f"## {titulo}\n\n{texto}\n")
        if titulo.startswith("2."):
            f.write("![setores](../viz/insights_fig/setores.png)\n\n")
        if titulo.startswith("1."):
            f.write("![pessoas](../viz/insights_fig/pessoas.png)\n\n"
                    "![enderecos](../viz/insights_fig/enderecos.png)\n\n")

print("PRONTO ->", SAIDA, flush=True)
print("DECK_HEADLINES:", deck, flush=True)
