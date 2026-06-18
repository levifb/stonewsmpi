# -*- coding: utf-8 -*-
"""
Gera uma visualizacao INTERATIVA (HTML) de alguns grupos economicos descobertos
pelo pipeline. Abra o arquivo gerado no navegador: arraste, de zoom, clique nos nos.

  no            = empresa (rotulo = CNPJ basico)
  tamanho do no = grau ponderado dentro do grupo (centralidade)
  cor do no     = cluster (grupo economico) ao qual pertence
  espessura     = peso da aresta (forca do vinculo societario)

Mostra so clusters de tamanho MEDIO (faixa legivel) — a maioria dos 626k clusters
sao pares/trincas, visualmente sem graca; os gigantes viram hairball.
"""

import pandas as pd
from pyvis.network import Network

GRAFO = "grafo_empresas.csv"
CLUSTERS = "clusters_empresas.csv"
SAIDA = "grupos_economicos.html"

# Tamanhos-alvo: escolhemos o cluster mais proximo de cada um (variedade visual).
ALVOS = [18, 30, 45, 70, 100, 140]
FAIXA = (15, 150)   # so consideramos clusters nesse intervalo

# Paleta de cores distintas, uma por cluster exibido.
CORES = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728",
         "#9467bd", "#17becf", "#e377c2", "#bcbd22"]


def escolher_clusters():
    """Pega, na faixa media, o cluster mais proximo de cada tamanho-alvo."""
    cl = pd.read_csv(CLUSTERS, sep=";", dtype={"cluster": str})
    tam = (cl.drop_duplicates("cluster")
             .set_index("cluster")["tamanho_cluster"])
    cand = tam[(tam >= FAIXA[0]) & (tam <= FAIXA[1])]
    escolhidos, usados = [], set()
    for alvo in ALVOS:
        # cluster com tamanho mais perto do alvo, ainda nao usado
        ordem = (cand - alvo).abs().sort_values()
        for cid in ordem.index:
            if cid not in usados:
                escolhidos.append(cid); usados.add(cid)
                break
    print("clusters escolhidos (id : tamanho):",
          [(c, int(tam[c])) for c in escolhidos])
    return cl, escolhidos


def main():
    cl, escolhidos = escolher_clusters()
    cor_de = {cid: CORES[i % len(CORES)] for i, cid in enumerate(escolhidos)}

    # empresas dos clusters escolhidos -> mapa empresa -> cluster
    sel = cl[cl["cluster"].isin(escolhidos)]
    emp_cluster = dict(zip(sel["empresa"], sel["cluster"]))
    empresas = set(emp_cluster)
    print(f"{len(empresas)} empresas nos {len(escolhidos)} grupos")

    # arestas entre essas empresas (varre o grafo em chunks; arquivo e grande)
    arestas = []
    grau_pond = {}
    for ch in pd.read_csv(GRAFO, sep=";", chunksize=500_000):
        m = ch[ch["empresa_a"].isin(empresas) & ch["empresa_b"].isin(empresas)]
        for a, b, peso in zip(m["empresa_a"], m["empresa_b"], m["peso"]):
            arestas.append((a, b, float(peso)))
            grau_pond[a] = grau_pond.get(a, 0) + float(peso)
            grau_pond[b] = grau_pond.get(b, 0) + float(peso)
    print(f"{len(arestas)} arestas internas")

    # ---- monta a rede ----
    net = Network(height="850px", width="100%", bgcolor="#0e1117",
                  font_color="#e6e6e6", directed=False,
                  cdn_resources="in_line",   # embute vis.js -> funciona OFFLINE
                  heading="Grupos econômicos descobertos pelo grafo societário "
                          "(amostra de clusters)")
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=110,
                   spring_strength=0.04, damping=0.4)

    for emp, cid in emp_cluster.items():
        wd = grau_pond.get(emp, 0.0)
        size = 10 + 5 * (wd ** 0.5)
        cnpj = emp[2:] if emp.startswith("E:") else emp
        net.add_node(emp, label=cnpj, color=cor_de[cid], size=size,
                     title=f"CNPJ {cnpj}<br>grupo {cid}<br>"
                           f"grau ponderado: {wd:.2f}")

    for a, b, peso in arestas:
        net.add_edge(a, b, width=max(1.0, peso * 2.5), color="#3a4250",
                     title=f"peso {peso:.2f}")

    net.set_options("""
    { "interaction": { "hover": true, "tooltipDelay": 80 },
      "nodes": { "borderWidth": 0, "font": { "size": 11, "color": "#cfd6dd" } },
      "edges": { "smooth": false, "color": { "opacity": 0.55 } } }
    """)
    # Escrevemos nos mesmos em UTF-8: write_html do pyvis usa cp1252 no Windows
    # e quebra ao embutir o vis.js (cdn_resources="in_line").
    html = net.generate_html(notebook=False)
    # Remove os 2 links de CDN do Bootstrap (so estilizam a pagina, nao o grafo)
    # para o arquivo ficar 100% offline.
    import re
    import json
    html = re.sub(r'\s*<(link|script)[^>]*bootstrap[^>]*>(</script>)?', '', html)

    # ---- injeta a barra de busca "digite um CNPJ -> acende o grupo" ----
    node_color = {emp: cor_de[cid] for emp, cid in emp_cluster.items()}
    basicos = sorted(emp[2:] if emp.startswith("E:") else emp for emp in empresas)
    opcoes = "".join(f"<option value='{b}'></option>" for b in basicos)
    busca = _BARRA_BUSCA.format(
        opcoes=opcoes,
        node_cluster=json.dumps(emp_cluster),
        node_color=json.dumps(node_color),
    )
    html = html.replace("<body>", "<body>\n" + busca, 1)

    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(html)
    # alguns CNPJs validos pra demonstrar ao vivo
    print(f"Pronto -> {SAIDA}  (abra no navegador)")
    print("CNPJs de exemplo pra testar a busca:", basicos[:6])


# HTML+JS da barra de busca, injetado no topo do <body> do arquivo gerado.
_BARRA_BUSCA = """
<div style="position:relative;z-index:999;background:#0e1117;padding:12px 18px;
            font-family:Arial,sans-serif;border-bottom:1px solid #2a2f3a">
  <span style="color:#e6e6e6;font-weight:bold;margin-right:10px">Buscar empresa:</span>
  <input id="cnpj-input" list="lista-cnpj" placeholder="CNPJ básico (8 dígitos)"
         onkeydown="if(event.key==='Enter')buscarGrupo()"
         style="padding:7px 11px;width:240px;border-radius:6px;border:1px solid #3a4250;
                background:#161a20;color:#e6e6e6;font-size:14px" />
  <datalist id="lista-cnpj">{opcoes}</datalist>
  <button onclick="buscarGrupo()"
          style="padding:7px 14px;margin-left:8px;border:0;border-radius:6px;
                 background:#2ca02c;color:#fff;font-weight:bold;cursor:pointer">
    Acender grupo</button>
  <button onclick="resetarGrupo()"
          style="padding:7px 14px;margin-left:4px;border:1px solid #3a4250;border-radius:6px;
                 background:#161a20;color:#cfd6dd;cursor:pointer">Limpar</button>
  <span id="busca-msg" style="color:#9aa4b0;margin-left:12px;font-size:14px"></span>
</div>
<script type="text/javascript">
  var NODE_CLUSTER = {node_cluster};
  var NODE_COLOR   = {node_color};
  function _todosIds() {{ return Object.keys(NODE_CLUSTER); }}
  function resetarGrupo() {{
    var upd = _todosIds().map(function(id) {{
      return {{ id: id, color: NODE_COLOR[id], font: {{ color: '#cfd6dd' }} }};
    }});
    nodes.update(upd);
    network.unselectAll();
    network.fit({{ animation: {{ duration: 500 }} }});
    document.getElementById('busca-msg').textContent = '';
  }}
  function buscarGrupo() {{
    var raw = document.getElementById('cnpj-input').value.replace(/\\D/g, '');
    var alvo = 'E:' + raw;
    var msg = document.getElementById('busca-msg');
    if (!(alvo in NODE_CLUSTER)) {{
      msg.style.color = '#e0734d';
      msg.textContent = 'CNPJ não está nesta amostra.';
      return;
    }}
    var cl = NODE_CLUSTER[alvo];
    var grupo = _todosIds().filter(function(x) {{ return NODE_CLUSTER[x] === cl; }});
    var upd = _todosIds().map(function(x) {{
      var dentro = NODE_CLUSTER[x] === cl;
      return {{ id: x,
               color: dentro ? NODE_COLOR[x] : '#20262f',
               font: {{ color: dentro ? '#ffffff' : '#363c45' }} }};
    }});
    nodes.update(upd);
    network.selectNodes(grupo);
    network.fit({{ nodes: grupo, animation: {{ duration: 700, easingFunction: 'easeInOutQuad' }} }});
    msg.style.color = '#2ca02c';
    msg.textContent = 'Grupo ' + cl + ' — ' + grupo.length + ' empresas acesas.';
  }}
</script>
"""


if __name__ == "__main__":
    main()
