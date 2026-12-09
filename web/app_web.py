# -*- coding: utf-8 -*-
"""
Versao WEB do explorador de grupos economicos — le de SQLite, nao da memoria.

  python web/app_web.py     -> http://localhost:5001

Diferencas em relacao ao app.py local (que continua intacto):
  - dados vem de web/grupos.db por indice, nao de dicts   -> ~50 MB de RAM
  - startup imediato (o local levava ~3 min carregando CSV)
  - telefone/e-mail nao existem no banco -> a validacao por CONTATO nao aparece
    aqui. A validacao por ENDERECO (o sinal mais forte) continua.
  - primeira tela e uma vitrine com grupos de exemplo, nao uma busca vazia.

Mesmo dataset: as 2.051.201 empresas seguem buscaveis.
"""

import os
import re
import sys
import json
import glob
import random
import sqlite3
import threading
from collections import defaultdict, Counter

import igraph as ig
from flask import Flask, jsonify, send_file, Response, request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "src"))
import rotulador_llm  # noqa: E402

DB = os.environ.get("GRUPOS_DB") or os.path.join(AQUI, "grupos.db")
EXEMPLOS_JSON = os.path.join(AQUI, "exemplos.json")

# O cache de rotulos mora AO LADO deste arquivo (nao no cwd), senao muda de lugar
# conforme de onde o app e iniciado.
rotulador_llm.CACHE_FILE = os.path.join(AQUI, "grupos_llm.json")
rotulador_llm._load_cache()

# Trava de custo: em producao NAO existe chave, entao o rotulador ja cai sozinho na
# heuristica. Mas se uma chave vazar pro ambiente por acidente, LLM_OFFLINE=1 impede
# que um visitante qualquer gaste cota chamando a API. Os exemplos da vitrine tem
# rotulo de IA de verdade porque o cache foi pre-aquecido localmente.
if os.environ.get("LLM_OFFLINE", "1") == "1":
    rotulador_llm._api_key = lambda: None

MAX_NODES = 1500      # acima disso o navegador engasga e vira hairball ilegivel
ADDR_CAP = 20         # endereco em mais que N empresas no pais = escritorio/virtual
BLOB_AVISO = 300      # acima disso o rotulo pode misturar sub-grupos
REFINAR_ACIMA = 300   # grupos maiores sao refinados (re-Louvain) no subgrafo
RES_LOCAL = 1.0       # resolucao default do refino local

app = Flask(__name__)


def _asset(nome):
    """vis-network servido localmente (sem CDN). Prefere web/vendor/; se nao existir,
    cai no pyvis instalado — assim o dev local funciona sem vendorizar nada, e o
    container de producao nao precisa de pyvis (que arrasta ipython/networkx)."""
    local = os.path.join(AQUI, "vendor", nome)
    if os.path.exists(local):
        return local
    import pyvis
    base = os.path.dirname(pyvis.__file__)
    return glob.glob(os.path.join(base, "**", "vis-9.1.2", nome), recursive=True)[0]


VIS_JS = _asset("vis-network.min.js")
VIS_CSS = _asset("vis-network.css")


# ----------------------------------------------------------------- banco ----
_local = threading.local()


def cx():
    """Conexao read-only por thread (o Flask roda threaded)."""
    c = getattr(_local, "cx", None)
    if c is None:
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, check_same_thread=False)
        c.execute("PRAGMA cache_size=-64000")   # 64 MB de page cache
        _local.cx = c
    return c


def meta():
    return dict(cx().execute("SELECT k, v FROM meta").fetchall())


def cluster_de(basico):
    r = cx().execute("SELECT cluster FROM empresa WHERE basico=?",
                     (basico,)).fetchone()
    return r[0] if r else None


def tamanho_cluster(c):
    r = cx().execute("SELECT tamanho FROM cluster WHERE id=?", (c,)).fetchone()
    return r[0] if r else 0


def membros(c, limite=None):
    q = "SELECT basico FROM empresa WHERE cluster=? ORDER BY forca DESC"
    if limite:
        q += f" LIMIT {int(limite)}"
    return [r[0] for r in cx().execute(q, (c,))]


def arestas(c):
    return cx().execute("SELECT a, b, peso FROM aresta WHERE cluster=?",
                        (c,)).fetchall()


def dados(basicos):
    """basico -> (razao, natureza, capital, porte, fantasia, cnae, addr_chave,
    endereco, addr_n, forca). Uma query so, em lotes (limite de variaveis)."""
    out = {}
    b = list(basicos)
    for i in range(0, len(b), 900):
        parte = b[i:i + 900]
        marc = ",".join("?" * len(parte))
        for row in cx().execute(f"""
            SELECT e.basico, e.razao, n.nome, e.capital, p.nome, e.fantasia,
                   c.nome, a.chave, a.endereco, a.n, e.forca
            FROM empresa e
            LEFT JOIN natureza n ON n.id = e.natureza_id
            LEFT JOIN porte    p ON p.id = e.porte_id
            LEFT JOIN cnae     c ON c.id = e.cnae_id
            LEFT JOIN addr     a ON a.id = e.addr_id
            WHERE e.basico IN ({marc})""", parte):
            out[row[0]] = row[1:]
    return out


# ------------------------------------------------------------- dominio ------
CORES = {
    "holding": {"background": "#e8a13a", "border": "#a9701d"},
    "ltda":    {"background": "#2ca02c", "border": "#1b6b1b"},
    "outras":  {"background": "#4a7fb5", "border": "#2f5e8c"},
}
_HOLDING_KW = ("PARTICIPA", "HOLDING", "EMPREEND", "INVESTIM", "INVESTMENT",
               "FUNDO", "GESTAO DE", "PATRIMONI")


def categoria(razao, natureza):
    r = (razao or "").upper()
    n = (natureza or "").upper()
    if "ANÔNIMA" in n or "ANONIMA" in n or "HOLDING" in n or \
            any(k in r for k in _HOLDING_KW):
        return "holding"
    if "LIMITADA" in n:
        return "ltda"
    return "outras"


def fmt_capital(v):
    s = f"{(v or 0):,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt(b):
    """25296033 -> 'E:25296033' (o front usa essa chave como id do no)."""
    return "E:%08d" % b


_refino_cache = {}


def _subcomunidades(cluster, res):
    """Re-Louvain no subgrafo do cluster, isolado, na resolucao `res`."""
    chave = (cluster, res)
    if chave in _refino_cache:
        return _refino_cache[chave]
    ars = arestas(cluster)
    m = {}
    if ars:
        g = ig.Graph.TupleList(((a, b, w) for a, b, w in ars),
                               weights=True, directed=False)
        try:
            ig.set_random_number_generator(random)
        except Exception:
            pass
        part, melhor_q = None, -1.0
        for semente in range(10):
            random.seed(semente)
            try:
                p = g.community_multilevel(weights=g.es["weight"], resolution=res)
            except TypeError:
                p = g.community_multilevel(weights=g.es["weight"])
            try:
                q = g.modularity(p.membership, weights=g.es["weight"], resolution=res)
            except TypeError:
                q = g.modularity(p.membership, weights=g.es["weight"])
            if q > melhor_q:
                melhor_q, part = q, p
        m = {g.vs[v]["name"]: c for c, comp in enumerate(part) for v in comp}
    if len(_refino_cache) > 200:      # nao deixa o cache crescer sem limite
        _refino_cache.clear()
    _refino_cache[chave] = m
    return m


def membros_do_grupo(basico, res=None):
    """(cluster, [basicos], refinado?, tamanho_original, chave_cache)."""
    if res is None:
        res = RES_LOCAL
    c = cluster_de(basico)
    if c is None:
        return None, [], False, 0, None
    tam = tamanho_cluster(c)
    if res <= 0 or tam <= REFINAR_ACIMA:
        return c, membros(c), False, tam, str(c)
    m = _subcomunidades(c, res)
    sc = m.get(basico)
    if sc is None:
        return c, membros(c), False, tam, str(c)
    todos = membros(c)
    sel = [e for e in todos if m.get(e) == sc]
    return c, sel, True, tam, f"{c}:{res}:{sc}"


# -------------------------------------------------------------- rotas -------
@app.route("/vis-network.min.js")
def _visjs():
    return send_file(VIS_JS, mimetype="application/javascript")


@app.route("/vis-network.css")
def _viscss():
    return send_file(VIS_CSS, mimetype="text/css")


@app.route("/exemplos")
def exemplos():
    try:
        with open(EXEMPLOS_JSON, encoding="utf-8") as f:
            return jsonify(json.load(f))
    except Exception:
        return jsonify([])


@app.route("/group/<cnpj>")
def group(cnpj):
    res = request.args.get("res", default=None, type=float)
    dig = re.sub(r"\D", "", cnpj)
    if not dig:
        return jsonify(found=False, query=cnpj, reason="Digite um CNPJ.")
    basico = int(dig[:8])
    c, emps, refinado, tam_orig, _ = membros_do_grupo(basico, res)
    if c is None:
        return jsonify(found=False, query=fmt(basico),
                       reason="CNPJ sem grupo: empresa de sócio único / isolada, "
                              "ou não consta no dataset.")
    tamanho = len(emps)
    nota = ""
    if refinado:
        nota = (f"Sub-grupo refinado de um grupo maior de {tam_orig:,} empresas "
                f"(resolução local).")

    d = dados(emps)
    sel = emps
    if tamanho > MAX_NODES:
        sel = sorted(emps, key=lambda e: -(d.get(e, (None,) * 10)[9] or 0))[:MAX_NODES]
        nota = ((nota + " ") if nota else "") + \
            f"Exibindo as {MAX_NODES} mais centrais de {tamanho:,}."
    selset = set(sel)

    # VALIDACAO POR ENDERECO: conta enderecos em >=2 empresas do grupo, ignorando
    # enderecos-servico (contador/virtual), que sao populosos demais pra validar.
    addr_count = Counter()
    endereco_empresas = defaultdict(list)
    for e in sel:
        r = d.get(e)
        if r and r[6] and (r[8] or 0) <= ADDR_CAP:
            addr_count[r[6]] += 1
            endereco_empresas[r[6]].append(e)
    setores = Counter()

    nodes = []
    for e in sel:
        r = d.get(e)
        if not r:
            continue
        razao, natureza, cap, porte, fantasia, cnae_nome, chave, endereco, an, wd = r
        wd = wd or 0.0
        if razao:
            cat, nome = categoria(razao, natureza), razao
            extra = (f"{natureza or '—'}<br>Capital: {fmt_capital(cap)} "
                     f"&nbsp;·&nbsp; Porte: {porte or '—'}<br>")
        else:
            cat, nome, extra = "outras", "%08d" % e, ""

        colocated = servico = False
        if cnae_nome:
            setores[cnae_nome] += 1
        if chave:
            if addr_count.get(chave, 0) >= 2:
                colocated = True
            elif (an or 0) > ADDR_CAP:
                servico = True

        label = nome if len(nome) <= 32 else nome[:30] + "…"
        title = f"<b>{nome}</b>"
        if fantasia:
            title += f" &nbsp;<i>({fantasia})</i>"
        title += "<br>"
        if cnae_nome:
            title += f"Atividade: {cnae_nome}<br>"
        title += extra
        if endereco:
            if colocated:
                title += f"Endereço: {endereco} &nbsp;📍 <b>mesma sede</b><br>"
                comp = [bb for bb in endereco_empresas[chave] if bb != e]
                for bb in comp[:15]:
                    rr = d.get(bb)
                    title += ("&nbsp;&nbsp;&nbsp;&nbsp;↪ "
                              f"{((rr[0] if rr and rr[0] else '%08d' % bb))[:46]}<br>")
                if len(comp) > 15:
                    title += f"&nbsp;&nbsp;&nbsp;&nbsp;… e mais {len(comp) - 15}<br>"
            elif servico:
                title += (f"Endereço: {endereco} <span style='color:#9aa4b0'>(serviço/"
                          f"contador — {an} empresas nacionais)</span><br>")
            else:
                title += f"Endereço: {endereco}<br>"
        title += f"CNPJ base {'%08d' % e} &nbsp;·&nbsp; grau ponderado {wd:.2f}"

        nodes.append({"id": fmt(e), "label": label, "value": wd, "title": title,
                      "color": dict(CORES[cat]), "tipo": cat,
                      "colocated": colocated})

    edges = [{"from": fmt(a), "to": fmt(b), "value": w, "title": f"peso {w:.2f}"}
             for (a, b, w) in arestas(c) if a in selset and b in selset]
    compart = {k: v for k, v in addr_count.items() if v >= 2}
    return jsonify(found=True, query=fmt(basico), cluster=c, size=tamanho,
                   shown=len(sel), note=nota, nodes=nodes, edges=edges,
                   colocated=sum(compart.values()), shared_addr=len(compart),
                   max_addr=max(compart.values()) if compart else 0,
                   setor=setores.most_common(1)[0][0] if setores else "",
                   refinado=refinado, original=tam_orig)


@app.route("/label/<cnpj>")
def label(cnpj):
    """Rotulo (marca + setor) do sub-grupo refinado do CNPJ buscado."""
    res = request.args.get("res", default=None, type=float)
    dig = re.sub(r"\D", "", cnpj)
    if not dig:
        return jsonify(found=False)
    c, emps, refinado, tam_orig, key = membros_do_grupo(int(dig[:8]), res)
    if c is None:
        return jsonify(found=False)
    top = emps[:150]                       # membros() ja vem por forca desc
    d = dados(top)
    amostra = []
    for e in top:
        r = d.get(e)
        amostra.append({"razao": (r[0] if r and r[0] else "%08d" % e),
                        "fantasia": (r[4] if r else "") or "",
                        "cnae_nome": (r[5] if r else "") or ""})
    r = rotulador_llm.rotular_grupo(key, amostra)
    return jsonify(found=True, size=len(emps), blob=(len(emps) > BLOB_AVISO),
                   refinado=refinado, **r)


# ------------------------------------------------------- analista IA -------
import agente  # noqa: E402

agente.configurar(sys.modules[__name__])
_agente_trava = threading.Semaphore(2)     # no maximo 2 perguntas ao mesmo tempo
_agente_hist = []                          # timestamps, para o limite por hora
AGENTE_POR_HORA = int(os.environ.get("AGENTE_POR_HORA", "60"))


@app.route("/perguntar", methods=["POST"])
def perguntar():
    """Analista IA com function calling (web/agente.py). So funciona com chave de
    API e LLM_OFFLINE=0; senao responde 503 e o front mostra o aviso."""
    import time as _t
    chave = rotulador_llm._api_key()
    if not chave:
        return jsonify(erro="Analista IA desligado nesta instância (sem chave de API)."), 503
    p = ((request.get_json(silent=True) or {}).get("pergunta") or "").strip()[:500]
    if not p:
        return jsonify(erro="pergunta vazia"), 400
    agora = _t.time()
    _agente_hist[:] = [x for x in _agente_hist if agora - x < 3600]
    if len(_agente_hist) >= AGENTE_POR_HORA:
        return jsonify(erro="limite de perguntas por hora atingido"), 429
    _agente_hist.append(agora)
    with _agente_trava:
        try:
            return jsonify(agente.perguntar(p, chave))
        except Exception as e:
            return jsonify(erro=f"falha no modelo: {type(e).__name__}"), 502


@app.route("/")
def index():
    m = meta()
    html = PAGINA.replace("{{EMPRESAS}}", f"{int(m.get('empresas', 0)):,}"
                          .replace(",", "."))
    html = html.replace("{{GRUPOS}}", f"{int(m.get('grupos', 0)):,}"
                        .replace(",", "."))
    return Response(html, mimetype="text/html")


PAGINA = r"""<!DOCTYPE html>
<html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grupos econômicos — quem é dono de quem no Brasil</title>
<link rel="stylesheet" href="/vis-network.css">
<script src="/vis-network.min.js"></script>
<style>
  html,body{margin:0;height:100%;background:#0e1117;color:#e6e6e6;
            font-family:-apple-system,Segoe UI,Arial,sans-serif;overflow:hidden}
  #bar{padding:10px 18px;border-bottom:1px solid #2a2f3a;display:flex;
       align-items:center;gap:8px;flex-wrap:wrap}
  #bar .marca{font-weight:700;font-size:15px;margin-right:4px}
  #bar .sub{color:#6b7480;font-size:12px;margin-right:12px}
  #q{padding:8px 11px;width:210px;border-radius:6px;border:1px solid #3a4250;
     background:#161a20;color:#e6e6e6;font-size:14px}
  button{padding:8px 15px;border:0;border-radius:6px;background:#2ca02c;
         color:#fff;font-weight:bold;cursor:pointer;font-size:14px}
  .ex{background:#232a35;color:#cfd6dd;font-weight:600;font-size:12.5px;
      padding:6px 11px;border:1px solid #2f3745}
  .ex:hover{background:#2d3644;color:#fff}
  #msg{margin-left:6px;color:#9aa4b0;font-size:13.5px}
  #net{height:calc(100% - 96px);width:100%}
  #legenda{position:absolute;right:16px;bottom:18px;z-index:5;
    background:rgba(22,26,32,0.94);border:1px solid #2a2f3a;border-radius:8px;
    padding:10px 13px;font-size:13px;color:#cfd6dd}
  #legenda .lt{font-weight:bold;color:#e6e6e6;margin-bottom:6px}
  #legenda .row{display:flex;align-items:center;gap:8px;margin:4px 0}
  #legenda .sw{width:14px;height:14px;border-radius:50%;display:inline-block;
    border:1px solid #0006}
  #legenda .star{color:#ffd24d;font-size:17px;width:14px;text-align:center}
  #grupo-label{position:absolute;left:16px;top:106px;z-index:5;max-width:44%;
    background:rgba(22,26,32,0.94);border:1px solid #2a2f3a;border-radius:8px;
    padding:9px 13px;font-size:14px;color:#e6e6e6;line-height:1.55}
  #grupo-label .tag{background:#1d3a2a;color:#7fe0a0;border-radius:4px;
    padding:1px 7px;font-size:12px;margin-left:6px}
  #grupo-label:empty{display:none}
  /* ---- cartao de abertura: explica antes de exigir que o visitante saiba um CNPJ */
  #intro{position:absolute;inset:0;z-index:20;display:flex;align-items:center;
    justify-content:center;background:rgba(14,17,23,0.93);backdrop-filter:blur(3px)}
  #intro .card{max-width:620px;padding:30px 34px;background:#161a20;
    border:1px solid #2a2f3a;border-radius:12px;box-shadow:0 12px 48px #000a}
  #intro h1{margin:0 0 4px;font-size:23px}
  #intro .lead{color:#9aa4b0;font-size:14.5px;line-height:1.62;margin:10px 0 0}
  #intro .num{display:flex;gap:26px;margin:20px 0 4px;flex-wrap:wrap}
  #intro .num div{font-size:12px;color:#6b7480}
  #intro .num b{display:block;font-size:21px;color:#7fe0a0;font-weight:700}
  #intro .go{margin-top:22px;width:100%;padding:11px;font-size:14.5px}
  #intro .fine{color:#5a626e;font-size:11.5px;margin-top:14px;line-height:1.5}
  #ia-btn{background:#3a2f5c}
  #ia{position:absolute;right:16px;top:62px;z-index:15;width:400px;max-height:72%;
    overflow:auto;background:rgba(22,26,32,0.97);border:1px solid #2a2f3a;
    border-radius:8px;padding:12px 14px;font-size:13.5px;line-height:1.55;display:none}
  #ia textarea{width:100%;box-sizing:border-box;height:58px;background:#0e1117;
    color:#e6e6e6;border:1px solid #3a4250;border-radius:6px;padding:7px;font:inherit}
  #ia .resp{white-space:pre-wrap;margin-top:10px}
  #ia .cnpj{color:#7fc7ff;cursor:pointer;text-decoration:underline dotted}
  #ia .trace{margin-top:10px;color:#6b7480;font-size:12px;font-family:Consolas,monospace}
  #ia .sug{color:#9aa4b0;font-size:12px;cursor:pointer;display:block;margin:2px 0}
  #ia .sug:hover{color:#e6e6e6}
  div.vis-tooltip{background:#161a20 !important;color:#e6e6e6 !important;
    border:1px solid #3a4250 !important;border-radius:6px !important;
    font-family:Arial,Helvetica,sans-serif !important;font-size:13px !important;
    padding:8px 11px !important;box-shadow:0 4px 16px #000a !important;
    max-width:460px !important;white-space:normal !important}
</style></head>
<body>
  <div id="bar">
    <span class="marca">Grupos econômicos</span>
    <span class="sub">rede societária do CNPJ</span>
    <input id="q" placeholder="CNPJ (8 primeiros dígitos)"
           onkeydown="if(event.key==='Enter')buscar()">
    <button onclick="buscar()">Buscar</button>
    <span id="exemplos"></span>
    <label style="color:#9aa4b0;font-size:13px;margin-left:8px">Refino:
      <input id="res" type="range" min="0" max="3" step="0.5" value="1"
        oninput="document.getElementById('resval').textContent=(this.value=='0'?'completo':this.value);"
        onchange="if(ULTIMO)buscar(ULTIMO);"
        style="vertical-align:middle;width:96px">
      <span id="resval" style="color:#cfd6dd;font-weight:bold">1</span></label>
    <button id="ia-btn" onclick="abrirIA()">🤖 Perguntar à IA</button>
    <span id="msg"></span>
  </div>
  <div id="ia">
    <textarea id="ia-q" placeholder="Ex.: A Telesisan faz parte de qual grupo? Quem mais está nele?"
      onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();perguntarIA();}"></textarea>
    <button onclick="perguntarIA()" style="margin-top:6px">Perguntar</button>
    <span class="sug" onclick="sugerir(this)">Quais empresas de mídia pertencem ao Grupo Silvio Santos?</span>
    <span class="sug" onclick="sugerir(this)">Como a Catagua Construtora se liga à Castelli Empreendimentos?</span>
    <div id="ia-r" class="resp"></div>
    <div id="ia-t" class="trace"></div>
  </div>
  <div id="net"></div>
  <div id="grupo-label"></div>
  <div id="legenda">
    <div class="lt">Legenda</div>
    <div class="row"><span class="sw" style="background:#e8a13a"></span>Holding / S.A.</div>
    <div class="row"><span class="sw" style="background:#2ca02c"></span>Ltda</div>
    <div class="row"><span class="sw" style="background:#4a7fb5"></span>Outras</div>
    <div class="row"><span class="star">&#9733;</span>Empresa buscada</div>
    <div class="row"><span style="width:14px;text-align:center">📍</span>Mesma sede de outra do grupo</div>
  </div>

  <div id="intro"><div class="card">
    <h1>Quem é dono de quem?</h1>
    <p class="lead">
      Empresas do mesmo dono raramente se declaram como grupo — mas se traem pela
      rede de sócios. Este projeto reconstrói essa rede a partir dos dados públicos
      do CNPJ e detecta <b>grupos econômicos</b> automaticamente.
      <br><br>
      A ideia central: o peso de uma ligação não mede a importância da pessoa, e sim
      <b>a chance de duas empresas serem do mesmo dono</b>. Um sócio-fundador
      compartilhado vale muito; um contador compartilhado, quase nada.
    </p>
    <div class="num">
      <div><b>{{EMPRESAS}}</b>empresas mapeadas</div>
      <div><b>{{GRUPOS}}</b>grupos detectados</div>
      <div><b>Louvain</b>+ IDF + cap de hub</div>
    </div>
    <button class="go" onclick="fechar()">Ver um grupo real →</button>
    <p class="fine">
      Fonte: Dados Públicos CNPJ (Receita Federal). Telefones e e-mails foram
      removidos desta versão pública. Passe o mouse nos nós para ver os detalhes.
    </p>
  </div></div>

<script>
  var container = document.getElementById('net');
  var network = null, ULTIMO = null, EX = [];

  function htmlTitle(html){
    var d = document.createElement('div'); d.innerHTML = html; return d;
  }
  var OPTIONS = {
    nodes:{ shape:'dot', scaling:{min:8,max:45}, borderWidth:1,
            color:{background:'#2ca02c', border:'#1b6b1b'},
            font:{color:'#cfd6dd', size:11} },
    edges:{ smooth:false, color:{color:'#3a4250', opacity:0.55} },
    physics:{ solver:'barnesHut',
              barnesHut:{gravitationalConstant:-8000, springLength:110,
                         springConstant:0.04, damping:0.4, centralGravity:0.3} },
    interaction:{ hover:true, tooltipDelay:80 }
  };

  // vitrine: botoes de grupos que valem a pena olhar (web/exemplos.json)
  fetch('/exemplos').then(function(r){return r.json();}).then(function(l){
    EX = l || [];
    var host = document.getElementById('exemplos');
    EX.forEach(function(e){
      var b = document.createElement('button');
      b.className = 'ex'; b.textContent = e.rotulo; b.title = e.desc || '';
      b.onclick = function(){ buscar(e.cnpj); };
      host.appendChild(b);
    });
  });

  function fechar(){
    document.getElementById('intro').style.display = 'none';
    if(!ULTIMO){ buscar(EX.length ? EX[0].cnpj : '', true); }
  }

  async function buscar(cnpj, silencioso){
    var v = (cnpj !== undefined && cnpj !== null && cnpj !== '')
            ? String(cnpj) : document.getElementById('q').value.trim();
    if(!v){ return; }
    document.getElementById('q').value = v;
    document.getElementById('intro').style.display = 'none';
    ULTIMO = v;
    var res = document.getElementById('res').value;
    var msg = document.getElementById('msg');
    msg.style.color = '#9aa4b0'; msg.textContent = 'buscando...';
    var r = await fetch('/group/' + encodeURIComponent(v) + '?res=' + res);
    var d = await r.json();
    if(!d.found){
      msg.style.color = '#e0734d'; msg.textContent = d.reason;
      document.getElementById('grupo-label').innerHTML = '';
      if(network){ network.destroy(); network = null; }
      return;
    }
    msg.style.color = '#2ca02c';
    var extra = '';
    if(d.colocated) extra += ' · 📍 ' + d.colocated + ' empresas em ' + d.shared_addr +
                             ' endereços compartilhados (maior sede: ' + d.max_addr + ')';
    if(d.setor) extra += ' · setor: ' + d.setor;
    msg.textContent = 'Grupo ' + d.cluster + ' — ' + d.size + ' empresas' +
                      (d.note ? ' · ' + d.note : '') + extra;

    var nodes = d.nodes.map(function(n){
      if(n.id === d.query){
        n.shape='star'; n.size=34; n.borderWidth=3;
        n.color={background:'#ffd24d', border:'#ffffff'};
        n.label='★ ' + n.label; n.font={color:'#ffffff', size:14, bold:true};
        n.shadow={enabled:true, color:'#ffd24d', size:26, x:0, y:0};
      } else if(n.colocated){
        n.label='📍 ' + n.label; n.borderWidth=3;
        n.color={background:n.color.background, border:'#ffffff'};
      }
      n.title = htmlTitle(n.title);
      return n;
    });
    var edges = d.edges.map(function(e){
      e.width = Math.max(1, e.value * 2.5);
      e.title = htmlTitle(e.title);
      return e;
    });
    if(network){ network.destroy(); }
    network = new vis.Network(container,
      {nodes:new vis.DataSet(nodes), edges:new vis.DataSet(edges)}, OPTIONS);
    network.once('stabilizationIterationsDone', function(){
      network.fit({animation:{duration:500}});
    });

    var lbl = document.getElementById('grupo-label');
    lbl.innerHTML = '🤖 analisando grupo…';
    fetch('/label/' + encodeURIComponent(v) + '?res=' + res)
      .then(function(r){ return r.json(); })
      .then(function(L){
        if(!L.found){ lbl.innerHTML=''; return; }
        var ia = (L.fonte || '').indexOf('IA') >= 0;
        var tag = '<span class="tag">' + (ia ? '🤖 IA' : '⚙️ heurística') + '</span>';
        var ref = L.refinado ? ' <span style="color:#7fc7ff;font-size:12px">' +
                  '(sub-grupo refinado)</span>' : '';
        lbl.innerHTML = '<b>Grupo:</b> ' + (L.nome_grupo || '—') +
                        ' &nbsp;·&nbsp; <b>Setor real:</b> ' + (L.setor_real || '—') +
                        tag + ref;
        if(L.blob){
          lbl.innerHTML += '<br><span style="color:#e8a13a;font-size:12px">' +
            '⚠ grupo grande (' + L.size + ' empresas) — pode misturar sub-grupos</span>';
        }
      })
      .catch(function(){ lbl.innerHTML=''; });
  }
  function abrirIA(){
    var p = document.getElementById('ia');
    p.style.display = (p.style.display === 'block') ? 'none' : 'block';
    fechar();
  }
  function sugerir(el){ document.getElementById('ia-q').value = el.textContent; perguntarIA(); }
  function esc(s){ return String(s).replace(/[&<>]/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c]; }); }
  async function perguntarIA(){
    var q = document.getElementById('ia-q').value.trim();
    if(!q) return;
    var R = document.getElementById('ia-r'), T = document.getElementById('ia-t');
    R.textContent = '🤖 investigando…'; T.textContent = '';
    try{
      var r = await fetch('/perguntar', {method:'POST',
        headers:{'Content-Type':'application/json'}, body: JSON.stringify({pergunta:q})});
      var d = await r.json();
      if(d.erro){ R.textContent = '⚠ ' + d.erro; return; }
      // CNPJs da resposta viram links que abrem o grafo
      R.innerHTML = esc(d.resposta).replace(/\b(\d{8})\b/g,
        '<span class="cnpj" onclick="buscar(\'$1\')">$1</span>');
      T.innerHTML = d.trace.map(function(t){
        return '→ ' + esc(t.ferramenta) + '(' + esc(JSON.stringify(t.args)) + ') ' +
               t.ms + 'ms' + (t.erro ? ' ⚠' : ''); }).join('<br>') +
        '<br>' + d.metricas.passos + ' passos · ' + d.metricas.latencia_s + 's · ' +
        (d.metricas.tokens_entrada + d.metricas.tokens_saida) + ' tokens';
    }catch(e){ R.textContent = '⚠ falha de rede'; }
  }
</script>
</body></html>"""


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
