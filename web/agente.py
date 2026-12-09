"""
Analista IA: responde perguntas em portugues sobre grupos economicos usando
FERRAMENTAS (function calling do Gemini) sobre o banco da versao web.

O modelo nao "sabe" nada do banco: ele decide quais consultas fazer, le os
resultados e responde citando CNPJs. Tudo que ele afirma sobre uma empresa tem que
ter vindo de uma ferramenta, e o trace (ferramenta, argumentos, tempo) volta junto
com a resposta para auditoria e para a avaliacao (tests/eval_agente.py).

Ferramentas:
  buscar_empresas(nome)                 -> candidatos por razao social / fantasia
  resumo_grupo(cnpj)                    -> tamanho, setores, municipios, principais membros
  explicar_ligacao(cnpj_a, cnpj_b)      -> mesmo grupo? caminho de ligacoes entre as duas
  filtrar_grupo(cnpj, texto)            -> membros do grupo cujo nome/CNAE/endereco contem texto

Uso: perguntar("quem controla a Telesisan?") -> {resposta, trace, metricas}
"""

import json
import re
import sys
import time
import unicodedata
from collections import Counter

import igraph as ig

W = None     # modulo app_web, injetado por configurar() (evita import circular)

MAX_PASSOS = 6
MODELO = "gemini-2.5-flash"

INSTRUCAO = (
    "Você é um analista de crédito que investiga grupos econômicos brasileiros usando "
    "uma base derivada dos dados públicos de CNPJ da Receita Federal. Um grupo é um "
    "conjunto de empresas ligadas por sócios e administradores em comum.\n"
    "Regras:\n"
    "- Use SEMPRE as ferramentas; não invente empresas, números ou relações.\n"
    "- Se o usuário der um nome, chame buscar_empresas primeiro e escolha o candidato "
    "mais plausível; se houver ambiguidade real, diga quais são as opções.\n"
    "- Cite o CNPJ básico de toda empresa que mencionar EXATAMENTE como veio da "
    "ferramenta: 8 dígitos, sem pontos, sem cortar zeros (ex.: 07146238).\n"
    "- A base não tem nomes de sócios nem contatos: se perguntarem, diga isso.\n"
    "- Responda em português, de forma direta, em no máximo 8 linhas."
)


def configurar(modulo_app):
    global W
    W = modulo_app


# ------------------------------------------------------------ ferramentas ---
def _cnpj(x):
    d = re.sub(r"\D", "", str(x or ""))
    return int(d[:8]) if d else None


def _sem_acento(s):
    """A Receita grava razao social sem acento; CNAE e endereco vem com."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).upper()


def _municipio(endereco):
    m = re.search(r",\s*([^,]+/[A-Z]{2})\s*$", endereco or "")
    return m.group(1) if m else ""


def _empresa(b, r):
    return {"cnpj": "%08d" % b, "razao": r[0], "fantasia": r[4] or "",
            "cnae": r[5] or "", "municipio": _municipio(r[7]),
            "capital": W.fmt_capital(r[2]), "natureza": r[1] or ""}


def buscar_empresas(nome: str) -> dict:
    """Busca empresas pela razão social ou nome fantasia (trecho do nome).
    Devolve até 10 candidatos com CNPJ, grupo e tamanho do grupo."""
    termo = "%" + re.sub(r"\s+", " ", _sem_acento(nome).strip()) + "%"
    if len(termo) < 5:
        return {"erro": "nome muito curto"}
    rows = W.cx().execute(
        "SELECT e.basico, e.cluster, k.tamanho FROM empresa e "
        "JOIN cluster k ON k.id = e.cluster "
        "WHERE e.razao LIKE ? OR e.fantasia LIKE ? "
        "ORDER BY k.tamanho DESC, e.forca DESC LIMIT 10", (termo, termo)).fetchall()
    d = W.dados([r[0] for r in rows])
    return {"candidatos": [dict(_empresa(b, d[b]), grupo=c, tamanho_grupo=t)
                           for b, c, t in rows if b in d]}


def resumo_grupo(cnpj: str) -> dict:
    """Resumo do grupo econômico de uma empresa: tamanho, setores e municípios
    mais comuns, capital somado e as 15 empresas mais centrais do grupo."""
    b = _cnpj(cnpj)
    c, emps, refinado, tam_orig, _ = W.membros_do_grupo(b) if b else (None,) * 5
    if c is None:
        return {"erro": f"CNPJ {cnpj} não está em nenhum grupo da base"}
    d = W.dados(emps)
    setores = Counter(d[e][5] for e in emps if e in d and d[e][5])
    munis = Counter(_municipio(d[e][7]) for e in emps if e in d and d[e][7])
    cap = sum(d[e][2] or 0 for e in emps if e in d)
    return {"grupo": c, "tamanho": len(emps),
            "observacao": (f"sub-grupo refinado de um aglomerado de {tam_orig} empresas"
                           if refinado else ""),
            "setores": setores.most_common(6), "municipios": munis.most_common(5),
            "capital_total": W.fmt_capital(cap),
            "principais": [_empresa(e, d[e]) for e in emps[:15] if e in d]}


def explicar_ligacao(cnpj_a: str, cnpj_b: str) -> dict:
    """Diz se duas empresas estão no mesmo grupo e mostra o caminho de ligações
    societárias entre elas (empresas intermediárias e força de cada ligação)."""
    a, b = _cnpj(cnpj_a), _cnpj(cnpj_b)
    ca, cb = W.cluster_de(a), W.cluster_de(b)
    if ca is None or cb is None:
        return {"erro": "uma das empresas não está na base"}
    if ca != cb:
        return {"mesmo_grupo": False, "grupo_a": ca, "grupo_b": cb,
                "nota": ("o algoritmo de comunidades colocou as duas em grupos "
                         "diferentes; isso NÃO prova que não exista nenhuma ligação "
                         "societária entre elas, só que ela é fraca frente às demais")}
    ars = W.arestas(ca)
    g = ig.Graph.TupleList(((x, y, w) for x, y, w in ars), weights=True)
    # caminho mais FORTE: custo = 1/peso
    g.es["custo"] = [1.0 / max(w, 1e-6) for w in g.es["weight"]]
    nomes = g.vs["name"]
    try:
        caminho = g.get_shortest_paths(nomes.index(a), nomes.index(b),
                                       weights="custo", output="vpath")[0]
    except ValueError:
        return {"mesmo_grupo": True, "caminho": []}
    ids = [nomes[i] for i in caminho]
    d = W.dados(ids)
    pesos = {frozenset((x, y)): w for x, y, w in ars}
    passos = []
    for x, y in zip(ids, ids[1:]):
        w = pesos.get(frozenset((x, y)), 0)
        passos.append({"de": "%08d" % x, "para": "%08d" % y, "forca": round(w, 2),
                       "tipo": ("forte (sócios/donos em comum ou participação direta)"
                                if w >= 1 else "moderada" if w >= 0.4 else "fraca")})
    return {"mesmo_grupo": True, "grupo": ca,
            "empresas_no_caminho": [_empresa(e, d[e]) for e in ids if e in d],
            "ligacoes": passos}


def filtrar_grupo(cnpj: str, texto: str) -> dict:
    """Lista empresas do grupo de `cnpj` cujo nome, CNAE ou endereço contém `texto`
    (ex.: 'SP', 'imobiliária', 'HOLDING'). Até 25 resultados."""
    b = _cnpj(cnpj)
    c, emps, _, _, _ = W.membros_do_grupo(b) if b else (None,) * 5
    if c is None:
        return {"erro": f"CNPJ {cnpj} não está em nenhum grupo da base"}
    t = _sem_acento(texto)
    d = W.dados(emps)
    achadas = [_empresa(e, d[e]) for e in emps if e in d and t in _sem_acento(" ".join(
        str(v or "") for v in (d[e][0], d[e][4], d[e][5], d[e][7])))]
    return {"grupo": c, "total": len(achadas), "empresas": achadas[:25]}


FERRAMENTAS = {f.__name__: f for f in
               (buscar_empresas, resumo_grupo, explicar_ligacao, filtrar_grupo)}


# ------------------------------------------------------------- guardrail ---
def corrigir_cnpjs(texto, trace):
    """O modelo as vezes corta o fim de um CNPJ ("6038310" em vez de 60383106).
    Todo numero de 6-7 digitos que for prefixo de UM UNICO CNPJ de 8 digitos visto
    nas ferramentas e' trocado pelo completo. Devolve (texto, [(errado, certo)])."""
    vistos = {n for t in trace for n in t.get("numeros", []) if len(n) == 8}
    correcoes = []

    def troca(m):
        n = m.group(0)
        cands = [v for v in vistos if v.startswith(n)]
        if len(cands) == 1 and n not in {x for t in trace for x in t.get("numeros", [])}:
            correcoes.append((n, cands[0]))
            return cands[0]
        return n

    return re.sub(r"(?<![\d.])\d{6,7}(?![\d.])", troca, texto), correcoes


# ------------------------------------------------------------------ loop -----
def perguntar(pergunta, api_key, modelo=MODELO):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=INSTRUCAO,
        tools=list(FERRAMENTAS.values()),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.2)
    conversa = [types.Content(role="user", parts=[types.Part(text=pergunta)])]
    trace, tok_in, tok_out, ini = [], 0, 0, time.time()

    def gerar():
        for t in range(4):
            try:
                return client.models.generate_content(model=modelo, contents=conversa,
                                                      config=config)
            except Exception as e:
                if t == 3 or not ("429" in str(e) or "503" in str(e)):
                    raise
                m = re.search(r"retry in ([\d.]+)s", str(e))
                time.sleep(float(m.group(1)) + 1 if m else 20 * (t + 1))

    for passo in range(MAX_PASSOS):
        resp = gerar()
        uso = resp.usage_metadata
        tok_in += (uso.prompt_token_count or 0) if uso else 0
        tok_out += (uso.candidates_token_count or 0) if uso else 0
        chamadas = resp.function_calls or []
        if not chamadas:
            texto, correcoes = corrigir_cnpjs(resp.text or "", trace)
            return {"resposta": texto, "trace": trace, "correcoes": correcoes,
                    "metricas": {"latencia_s": round(time.time() - ini, 2),
                                 "passos": passo + 1, "tokens_entrada": tok_in,
                                 "tokens_saida": tok_out,
                                 "cnpjs_corrigidos": len(correcoes)}}
        conversa.append(resp.candidates[0].content)
        partes = []
        for fc in chamadas:
            t0 = time.time()
            try:
                saida = FERRAMENTAS[fc.name](**(fc.args or {}))
            except Exception as e:                       # o modelo ve o erro e corrige
                saida = {"erro": f"{type(e).__name__}: {e}"}
            trace.append({"ferramenta": fc.name, "args": dict(fc.args or {}),
                          "ms": round(1000 * (time.time() - t0)),
                          "erro": saida.get("erro"),
                          # numeros que a ferramenta mostrou (CNPJ, id de grupo,
                          # capital...), base do teste de alucinacao da avaliacao
                          "numeros": sorted(set(re.findall(
                              r"(?<!\d)\d{6,8}(?!\d)",
                              re.sub(r"(?<=\d)[.\-/](?=\d)", "",
                                     json.dumps(saida, ensure_ascii=False)))))})
            partes.append(types.Part.from_function_response(name=fc.name,
                                                            response=saida))
        conversa.append(types.Content(role="user", parts=partes))

    return {"resposta": "Não consegui concluir a análise dentro do limite de passos.",
            "trace": trace, "metricas": {"latencia_s": round(time.time() - ini, 2),
                                         "passos": MAX_PASSOS, "tokens_entrada": tok_in,
                                         "tokens_saida": tok_out}}


if __name__ == "__main__":
    # teste rapido: python web/agente.py "pergunta"
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("LLM_OFFLINE", "0")
    import app_web
    import rotulador_llm
    configurar(app_web)
    r = perguntar(" ".join(sys.argv[1:]) or "Quem controla o SBT?",
                  rotulador_llm._api_key())
    print(json.dumps(r, ensure_ascii=False, indent=2))
