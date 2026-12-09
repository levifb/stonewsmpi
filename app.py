# -*- coding: utf-8 -*-
"""
Mini-app local para explorar grupos economicos: digite um CNPJ e o grupo dele
(o cluster do Louvain) aparece na tela. Funciona para QUALQUER empresa do dataset.

  python app.py        -> http://localhost:5000

Le clusters_empresas.csv e grafo_empresas.csv na memoria uma vez ao iniciar.
"""

import os
import re
import glob
import random
from collections import defaultdict, Counter

import pandas as pd
import pyvis
import igraph as ig
from flask import Flask, jsonify, send_file, Response, request

import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import rotulador_llm  # noqa: E402

CLUSTERS = "output/clusters_empresas.csv"
GRAFO = "output/grafo_empresas.csv"
MAX_NODES = 1500  # so ~36 clusters (de 626k) passam disso; o resto renderiza inteiro.
                  # Acima disso o navegador fica lento (e vira hairball ilegivel).
ADDR_CAP = 20     # endereco com MAIS de N empresas (na amostra inteira) = escritorio
                  # de contabilidade / virtual; NAO valida sede comum (cap tipo-hub).
BLOB_AVISO = 300  # grupos acima disso podem ser "blobs" (sub-grupos fundidos);
                  # o rotulo da IA pode misturar grupos -> avisamos no painel.
CONTATO_CAP = 20  # telefone/e-mail em mais que isso = contato de serviço/contador;
                  # nao valida como contato comum (mesma logica do cap de endereco).
REFINAR_ACIMA = 300  # grupos maiores que isso sao REFINADOS localmente (re-Louvain
                     # no subgrafo) p/ revelar o sub-grupo real do CNPJ buscado.
RES_LOCAL = 1.0      # resolucao DEFAULT do refino local. Ajustavel por ?res= e pelo
                     # slider no painel (0 = grupo completo, maior = mais apertado).

app = Flask(__name__)

# ---- assets do vis.js que vieram com o pyvis (para rodar offline) ----
_base = os.path.dirname(pyvis.__file__)
VIS_JS = glob.glob(os.path.join(_base, "**", "vis-9.1.2", "vis-network.min.js"),
                   recursive=True)[0]
VIS_CSS = glob.glob(os.path.join(_base, "**", "vis-9.1.2", "vis-network.css"),
                    recursive=True)[0]


def carregar():
    """Carrega os dados na memoria e pre-agrupa por cluster."""
    print("[1/2] carregando clusters...", flush=True)
    cl = pd.read_csv(CLUSTERS, sep=";", dtype=str)
    cnpj_cluster = dict(zip(cl["empresa"], cl["cluster"]))
    cluster_emp = defaultdict(list)
    for emp, c in cnpj_cluster.items():
        cluster_emp[c].append(emp)

    print("[2/2] carregando arestas...", flush=True)
    cluster_edges = defaultdict(list)
    forca = defaultdict(float)
    for ch in pd.read_csv(GRAFO, sep=";", chunksize=500_000):
        for a, b, w in zip(ch["empresa_a"], ch["empresa_b"], ch["peso"]):
            ca = cnpj_cluster.get(a)
            if ca is not None and ca == cnpj_cluster.get(b):
                w = float(w)
                cluster_edges[ca].append((a, b, w))
                forca[a] += w
                forca[b] += w
    print(f"PRONTO: {len(cnpj_cluster):,} empresas, {len(cluster_emp):,} grupos. "
          f"Servidor em http://localhost:5000", flush=True)
    return cnpj_cluster, cluster_emp, cluster_edges, forca


CNPJ_CLUSTER, CLUSTER_EMP, CLUSTER_EDGES, FORCA = carregar()


def carregar_info():
    """Carrega empresas_info.csv (razao, natureza, capital, porte) se existir."""
    info = {}
    try:
        di = pd.read_csv("output/empresas_info.csv", sep=";", dtype=str,
                         keep_default_na=False)
    except FileNotFoundError:
        print("AVISO: empresas_info.csv ausente -> rótulos só com CNPJ. "
              "Rode enriquecer_empresas.py.", flush=True)
        return info
    for b, razao, nat, cap, porte in zip(di["basico"], di["razao"],
                                         di["natureza"], di["capital"],
                                         di["porte"]):
        try:
            capf = float(cap)
        except ValueError:
            capf = 0.0
        info[b] = (razao, nat, capf, porte)
    print(f"INFO: {len(info):,} empresas com razão social carregada.", flush=True)
    return info


INFO = carregar_info()


def carregar_estab():
    """Carrega estabelecimentos_info.csv: info por empresa + frequência nacional de
    endereço e de contato (tel/e-mail), para distinguir real de serviço."""
    info = {}
    addr_global = Counter()
    tel, email = {}, {}
    contato_global = Counter()
    try:
        di = pd.read_csv("output/estabelecimentos_info.csv", sep=";", dtype=str,
                         keep_default_na=False)
    except FileNotFoundError:
        print("AVISO: estabelecimentos_info.csv ausente -> sem CNAE/endereço. "
              "Rode enriquecer_estabelecimentos.py.", flush=True)
        return info, addr_global, tel, email, contato_global
    tem_contato = "telefone" in di.columns   # compatível com o arquivo antigo
    tels = di["telefone"] if tem_contato else [""] * len(di)
    emails = di["email"] if tem_contato else [""] * len(di)
    for b, fant, cnae, cnae_nome, endereco, addr, t, e in zip(
            di["basico"], di["fantasia"], di["cnae"], di["cnae_nome"],
            di["endereco"], di["addr_key"], tels, emails):
        info[b] = (fant, cnae_nome, endereco, addr)
        if addr:
            addr_global[addr] += 1
        if t and len(t) >= 8:
            k = "T:" + t; tel[b] = k; contato_global[k] += 1
        if e and "@" in e:
            k = "M:" + e; email[b] = k; contato_global[k] += 1
    servico = sum(1 for v in addr_global.values() if v > ADDR_CAP)
    print(f"ESTAB: {len(info):,} empresas. {servico:,} endereços-serviço (> {ADDR_CAP}). "
          f"Contato em {len(tel):,} tel / {len(email):,} e-mail.", flush=True)
    return info, addr_global, tel, email, contato_global


ESTAB, ADDR_GLOBAL, TEL, EMAIL, CONTATO_GLOBAL = carregar_estab()

# cor por tipo de empresa (holding/S.A. costumam ser as controladoras)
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
    s = f"{v:,.2f}"  # 1,234,567.89
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


_refino_cache = {}   # cluster -> {no: sub-comunidade}  (membership do refino local)


def _subcomunidades(cluster, res):
    """Re-Louvain no subgrafo do cluster, em isolamento, na resolução `res`."""
    chave = (cluster, res)
    if chave in _refino_cache:
        return _refino_cache[chave]
    arestas = CLUSTER_EDGES.get(cluster, [])
    m = {}
    if arestas:
        g = ig.Graph.TupleList(((a, b, w) for a, b, w in arestas),
                               weights=True, directed=False)
        # determinístico e de qualidade: roda N vezes com sementes fixas e fica com a
        # partição de MAIOR modularidade (melhor separação — não vicia num exemplo).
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
    _refino_cache[chave] = m
    return m


def membros_do_grupo(chave, res=None):
    """(cluster, empresas, refinado?, tamanho_original, chave_cache). Grupos grandes
    são refinados ao sub-grupo do CNPJ buscado. res=0 desliga o refino (grupo cheio)."""
    if res is None:
        res = RES_LOCAL
    c = CNPJ_CLUSTER.get(chave)
    if c is None:
        return None, [], False, 0, None
    todos = CLUSTER_EMP[c]
    tam = len(todos)
    if res <= 0 or tam <= REFINAR_ACIMA:
        return c, todos, False, tam, c
    m = _subcomunidades(c, res)
    sc = m.get(chave)
    if sc is None:
        return c, todos, False, tam, c
    membros = [e for e in todos if m.get(e) == sc]
    return c, membros, True, tam, f"{c}:{res}:{sc}"


@app.route("/vis-network.min.js")
def _visjs():
    return send_file(VIS_JS, mimetype="application/javascript")


@app.route("/vis-network.css")
def _viscss():
    return send_file(VIS_CSS, mimetype="text/css")


@app.route("/group/<cnpj>")
def group(cnpj):
    res = request.args.get("res", default=None, type=float)
    chave = "E:" + re.sub(r"\D", "", cnpj)
    c, emps, refinado, tam_orig, _ = membros_do_grupo(chave, res)
    if c is None:
        return jsonify(found=False, query=chave,
                       reason="CNPJ sem grupo: empresa de sócio único / isolada, "
                              "ou não consta no dataset.")
    tamanho = len(emps)
    nota = ""
    if refinado:
        nota = (f"Sub-grupo refinado de um grupo maior de {tam_orig:,} empresas "
                f"(resolução local).")
    sel = emps
    if tamanho > MAX_NODES:
        sel = sorted(emps, key=lambda e: -FORCA.get(e, 0.0))[:MAX_NODES]
        nota = ((nota + " ") if nota else "") + \
            f"Exibindo as {MAX_NODES} mais centrais de {tamanho:,}."
    selset = set(sel)

    # VALIDAÇÃO POR ENDEREÇO: conta endereços presentes em >=2 empresas do grupo,
    # IGNORANDO endereços-serviço (escritório de contador/virtual, muito populosos).
    addr_count = Counter()
    endereco_empresas = defaultdict(list)  # addr_key -> [basicos compartilhadores]
    for e in sel:
        b = e[2:]
        est = ESTAB.get(b)
        if est and est[3] and ADDR_GLOBAL.get(est[3], 0) <= ADDR_CAP:
            addr_count[est[3]] += 1
            endereco_empresas[est[3]].append(b)
    # VALIDAÇÃO POR CONTATO: tel/e-mail compartilhado (excluindo contatos-serviço)
    contato_count = Counter()
    contato_empresas = defaultdict(list)   # contato_key -> [basicos compartilhadores]
    for e in sel:
        b = e[2:]
        for k in (TEL.get(b), EMAIL.get(b)):
            if k and CONTATO_GLOBAL.get(k, 0) <= CONTATO_CAP:
                contato_count[k] += 1
                contato_empresas[k].append(b)
    contatos_compart = {k for k, v in contato_count.items() if v >= 2}
    setores = Counter()

    nodes = []
    for e in sel:
        b = e[2:]
        wd = FORCA.get(e, 0.0)
        info = INFO.get(b)
        est = ESTAB.get(b)
        if info:
            razao, natureza, cap, porte = info
            cat, nome = categoria(razao, natureza), razao
            extra = f"{natureza}<br>Capital: {fmt_capital(cap)} &nbsp;·&nbsp; Porte: {porte}<br>"
        else:
            cat, nome, extra = "outras", b, ""

        fantasia = cnae_nome = endereco = ""
        colocated = False
        servico = False
        if est:
            fantasia, cnae_nome, endereco, addr = est
            if cnae_nome:
                setores[cnae_nome] += 1
            if addr:
                if addr_count.get(addr, 0) >= 2:
                    colocated = True
                elif ADDR_GLOBAL.get(addr, 0) > ADDR_CAP:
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
                comp = [bb for bb in endereco_empresas[addr] if bb != b]
                for bb in comp[:15]:
                    inf = INFO.get(bb)
                    title += f"&nbsp;&nbsp;&nbsp;&nbsp;↪ {(inf[0] if inf else bb)[:46]}<br>"
                if len(comp) > 15:
                    title += f"&nbsp;&nbsp;&nbsp;&nbsp;… e mais {len(comp) - 15}<br>"
            elif servico:
                title += (f"Endereço: {endereco} <span style='color:#9aa4b0'>(serviço/"
                          f"contador — {ADDR_GLOBAL.get(addr, 0)} empresas nacionais)"
                          f"</span><br>")
            else:
                title += f"Endereço: {endereco}<br>"
        contato_ok = (TEL.get(b) in contatos_compart) or (EMAIL.get(b) in contatos_compart)
        if contato_ok:
            title += "📞 <b>contato (tel/e-mail) compartilhado</b><br>"
            vistos, comp = set(), []
            for kk in (TEL.get(b), EMAIL.get(b)):
                if kk in contatos_compart:
                    for bb in contato_empresas[kk]:
                        if bb != b and bb not in vistos:
                            vistos.add(bb)
                            comp.append(bb)
            for bb in comp[:15]:
                inf = INFO.get(bb)
                title += f"&nbsp;&nbsp;&nbsp;&nbsp;↪ {(inf[0] if inf else bb)[:46]}<br>"
            if len(comp) > 15:
                title += f"&nbsp;&nbsp;&nbsp;&nbsp;… e mais {len(comp) - 15}<br>"
        title += f"CNPJ base {b} &nbsp;·&nbsp; grau ponderado {wd:.2f}"

        nodes.append({"id": e, "label": label, "value": wd, "title": title,
                      "color": dict(CORES[cat]), "tipo": cat,
                      "colocated": colocated, "contato": contato_ok})

    edges = [{"from": a, "to": b, "value": w, "title": f"peso {w:.2f}"}
             for (a, b, w) in CLUSTER_EDGES[c] if a in selset and b in selset]
    compart = {k: v for k, v in addr_count.items() if v >= 2}
    n_colo = sum(compart.values())          # empresas em algum endereço compartilhado
    n_shared_addr = len(compart)            # quantos endereços distintos são compartilhados
    max_addr = max(compart.values()) if compart else 0   # maior sede única
    top_setor = setores.most_common(1)[0][0] if setores else ""
    n_contato = sum(1 for n in nodes if n.get("contato"))
    return jsonify(found=True, query=chave, cluster=c, size=tamanho,
                   shown=len(sel), note=nota, nodes=nodes, edges=edges,
                   colocated=n_colo, shared_addr=n_shared_addr, max_addr=max_addr,
                   contato=n_contato, setor=top_setor, refinado=refinado,
                   original=tam_orig)


@app.route("/label/<cnpj>")
def label(cnpj):
    """Rótulo via LLM (marca + setor) sobre o SUB-GRUPO refinado do CNPJ buscado."""
    res = request.args.get("res", default=None, type=float)
    chave = "E:" + re.sub(r"\D", "", cnpj)
    c, emps, refinado, tam_orig, key = membros_do_grupo(chave, res)
    if c is None:
        return jsonify(found=False)
    # passa uma amostra ampla (heurística usa breadth; o LLM corta p/ MAX_EMPRESAS)
    emps_ord = sorted(emps, key=lambda e: -FORCA.get(e, 0.0))[:150]
    dados = []
    for e in emps_ord:
        b = e[2:]
        info = INFO.get(b)
        est = ESTAB.get(b)
        dados.append({"razao": info[0] if info else b,
                      "fantasia": est[0] if est else "",
                      "cnae_nome": est[1] if est else ""})
    r = rotulador_llm.rotular_grupo(key, dados)
    return jsonify(found=True, size=len(emps), blob=(len(emps) > BLOB_AVISO),
                   refinado=refinado, **r)


@app.route("/")
def index():
    return Response(PAGINA, mimetype="text/html")


PAGINA = r"""<!DOCTYPE html>
<html lang="pt-br"><head><meta charset="utf-8">
<title>Grupos econômicos — busca por CNPJ</title>
<link rel="stylesheet" href="/vis-network.css">
<script src="/vis-network.min.js"></script>
<style>
  html,body{margin:0;height:100%;background:#0e1117;color:#e6e6e6;
            font-family:Arial,Helvetica,sans-serif}
  #bar{padding:12px 18px;border-bottom:1px solid #2a2f3a;display:flex;
       align-items:center;gap:8px;flex-wrap:wrap}
  #bar b{margin-right:6px}
  #q{padding:8px 11px;width:260px;border-radius:6px;border:1px solid #3a4250;
     background:#161a20;color:#e6e6e6;font-size:14px}
  button{padding:8px 15px;border:0;border-radius:6px;background:#2ca02c;
         color:#fff;font-weight:bold;cursor:pointer;font-size:14px}
  #msg{margin-left:6px;color:#9aa4b0;font-size:14px}
  #net{height:calc(100% - 92px);width:100%}
  .hint{color:#6b7480;font-size:12px;width:100%;margin-top:2px}
  #legenda{position:absolute;right:16px;top:104px;z-index:5;
    background:rgba(22,26,32,0.94);border:1px solid #2a2f3a;border-radius:8px;
    padding:10px 13px;font-size:13px;color:#cfd6dd}
  #legenda .lt{font-weight:bold;color:#e6e6e6;margin-bottom:6px}
  #legenda .row{display:flex;align-items:center;gap:8px;margin:4px 0}
  #legenda .sw{width:14px;height:14px;border-radius:50%;display:inline-block;
    border:1px solid #0006}
  #legenda .star{color:#ffd24d;font-size:17px;width:14px;text-align:center;
    line-height:14px}
  #grupo-label{position:absolute;left:16px;top:104px;z-index:5;max-width:46%;
    background:rgba(22,26,32,0.94);border:1px solid #2a2f3a;border-radius:8px;
    padding:9px 13px;font-size:14px;color:#e6e6e6;line-height:1.55}
  #grupo-label .tag{background:#1d3a2a;color:#7fe0a0;border-radius:4px;
    padding:1px 7px;font-size:12px;margin-left:6px}
  #grupo-label:empty{display:none}
  div.vis-tooltip{background:#161a20 !important;color:#e6e6e6 !important;
    border:1px solid #3a4250 !important;border-radius:6px !important;
    font-family:Arial,Helvetica,sans-serif !important;font-size:13px !important;
    padding:8px 11px !important;box-shadow:0 4px 16px #000a !important}
</style></head>
<body>
  <div id="bar">
    <b>Buscar empresa:</b>
    <input id="q" placeholder="CNPJ (8 dígitos do CNPJ básico)"
           onkeydown="if(event.key==='Enter')buscar()">
    <button onclick="buscar()">Mostrar grupo</button>
    <label style="color:#9aa4b0;font-size:13px;margin-left:14px">Refino do grupo:
      <input id="res" type="range" min="0" max="3" step="0.5" value="1"
        oninput="document.getElementById('resval').textContent=(this.value=='0'?'grupo completo':this.value);"
        onchange="if(document.getElementById('q').value.trim())buscar();"
        style="vertical-align:middle;width:120px">
      <span id="resval" style="color:#cfd6dd;font-weight:bold">1</span></label>
    <span id="msg"></span>
    <div class="hint">Funciona para qualquer empresa do dataset · tamanho do nó =
      grau ponderado · espessura = peso do vínculo · passe o mouse para ver razão
      social, natureza, capital e porte.</div>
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
<script>
  var container = document.getElementById('net');
  var network = null;
  // vis-network so renderiza HTML no tooltip se o title for um elemento DOM
  // (string vira texto puro -> mostrava as tags <b>/<br> cruas).
  function htmlTitle(html){
    var d = document.createElement('div');
    d.innerHTML = html;
    return d;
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
  async function buscar(){
    var v = document.getElementById('q').value.trim();
    var res = document.getElementById('res').value;
    var msg = document.getElementById('msg');
    if(!v){ return; }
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
    if(d.contato) extra += ' · 📞 ' + d.contato + ' com contato compartilhado';
    if(d.setor) extra += ' · setor: ' + d.setor;
    msg.textContent = 'Grupo ' + d.cluster + ' — ' + d.size +
                      ' empresas' + (d.note ? ' · ' + d.note : '') + extra;
    var nodes = d.nodes.map(function(n){
      if(n.id === d.query){
        n.shape = 'star';
        n.size = 34;
        n.color = {background:'#ffd24d', border:'#ffffff'};
        n.borderWidth = 3;
        n.label = '★ ' + n.label;
        n.font = {color:'#ffffff', size:14, bold:true};
        n.shadow = {enabled:true, color:'#ffd24d', size:26, x:0, y:0};
      } else if(n.colocated){
        n.label = '📍 ' + n.label;       // mesma sede de outra do grupo
        n.borderWidth = 3;
        n.color = {background:n.color.background, border:'#ffffff'};
      }
      n.title = htmlTitle(n.title);       // renderiza o HTML do tooltip
      return n;
    });
    var edges = d.edges.map(function(e){
      e.width = Math.max(1, e.value * 2.5);
      e.title = htmlTitle(e.title);
      return e;
    });
    var data = { nodes:new vis.DataSet(nodes), edges:new vis.DataSet(edges) };
    if(network){ network.destroy(); }
    network = new vis.Network(container, data, OPTIONS);
    network.once('stabilizationIterationsDone', function(){
      network.fit({animation:{duration:500}});
    });

    // rótulo do grupo via LLM (não bloqueia o grafo)
    var lbl = document.getElementById('grupo-label');
    lbl.innerHTML = '🤖 analisando grupo…';
    fetch('/label/' + encodeURIComponent(v) + '?res=' + res)
      .then(function(r){ return r.json(); })
      .then(function(L){
        if(!L.found){ lbl.innerHTML = ''; return; }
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
      .catch(function(){ lbl.innerHTML = ''; });
  }
</script>
</body></html>"""


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
