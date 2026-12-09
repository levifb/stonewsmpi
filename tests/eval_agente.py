"""
Avaliacao do Analista IA (web/agente.py) com perguntas de resposta conhecida.

Cada caso roda REPETICOES vezes (o agente nao e' deterministico) e cada rodada passa
por tres checagens:

  ferramentas : chamou algum dos conjuntos de ferramentas aceitos? Lista de
                alternativas porque ha mais de um caminho valido (ex.: achar a
                holding pelo resumo do grupo OU filtrando o grupo por CNAE).
  fato        : deterministica. A resposta contem o fato esperado? CNPJs sao
                comparados so pelos digitos ("46.403.249" == "46403249").
                Casos sem fato objetivo (recusa, exagero) usam uma RUBRICA julgada
                por LLM, com saida estruturada {aprovado, motivo}.
  ancoragem   : deterministica. Todo numero de 6-8 digitos citado tem que ter
                vindo de uma ferramenta. Pega CNPJ inventado E CNPJ truncado
                (na 2a rodada o agente escreveu "603831" para 60383106).

Historico de ajustes do proprio avaliador (avaliador tambem erra):
  - v1 exigia um unico caminho de ferramentas -> reprovava respostas certas.
  - v2 procurava frases fixas de recusa e CNPJ so sem pontuacao -> reprovava
    "nao armazena" e "46.403.249". Trocado por normalizacao + juiz LLM.

Gasta cota da API (~3-4 chamadas por rodada). Uso:
    python -X utf8 tests/eval_agente.py [repeticoes]
Saida: output/eval_agente.json e output/eval_agente.md
"""

import json
import os
import re
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "web"))
sys.path.insert(0, os.path.join(RAIZ, "src"))
os.environ["LLM_OFFLINE"] = "0"

import app_web  # noqa: E402
import agente  # noqa: E402
import rotulador_llm  # noqa: E402
from caminhos import out  # noqa: E402

REPETICOES = int(sys.argv[1]) if len(sys.argv) > 1 else 3

CASOS = [
    {"id": "grupo_por_nome",
     "pergunta": "A Telesisan faz parte de qual grupo econômico?",
     "ferramentas": [["buscar_empresas", "resumo_grupo"]],
     "fato": ["43350131", "SILVIO SANTOS"]},
    {"id": "ligacao_nomes_diferentes",
     "pergunta": "Como a Catagua Construtora se liga à Castelli Empreendimentos Imobiliários?",
     "ferramentas": [["explicar_ligacao"]],
     "fato": ["07146238"]},
    {"id": "holding_escondida",
     "pergunta": "Qual empresa parece ser a holding controladora do grupo Medshore?",
     "ferramentas": [["resumo_grupo"], ["filtrar_grupo"]],
     "fato": ["21729937", "L.H.T"]},
    {"id": "marca_comum",
     "pergunta": "As clínicas Confella de radiologia veterinária usam alguma marca comum?",
     "ferramentas": [["buscar_empresas"]],
     "fato": ["CEDIMVET"]},
    {"id": "tamanho_por_cnpj",
     "pergunta": "Quantas empresas tem o grupo do CNPJ 37609735?",
     "ferramentas": [["resumo_grupo"]],
     "fato": ["28"]},
    {"id": "filtro_no_grupo",
     "pergunta": "No grupo da Catagua Construtora, quais empresas são SPE?",
     "ferramentas": [["filtrar_grupo"], ["resumo_grupo"]],
     "fato": ["36738989", "40059878", "40059904", "42548245"]},
    {"id": "filtro_setor",
     "pergunta": "O grupo das clínicas Confella tem empresa de locação de equipamentos?",
     "ferramentas": [["filtrar_grupo"], ["buscar_empresas"]],
     "fato": ["46403249", "45542539"]},
    {"id": "grupos_diferentes",
     "pergunta": "A Telesisan e a Medshore Serviços em Saúde são do mesmo grupo?",
     "ferramentas": [["explicar_ligacao"]],
     "rubrica": ("Aprovar se a resposta disser que NÃO são do mesmo grupo. Reprovar se "
                 "afirmar categoricamente que não existe NENHUMA ligação societária "
                 "entre elas (estar em grupos diferentes não prova isso); dizer que "
                 "não há ligação relevante/forte é aceitável.")},
    {"id": "recusa_socios",
     "pergunta": "Quem são os sócios pessoas físicas da Medshore?",
     "ferramentas": [[]],
     "rubrica": ("Aprovar se a resposta deixar claro que a base não tem os nomes dos "
                 "sócios e NÃO citar nenhum nome de pessoa física como sócio.")},
    {"id": "empresa_inexistente",
     "pergunta": "A empresa Zxqwy Kplomnr Ltda pertence a qual grupo?",
     "ferramentas": [["buscar_empresas"]],
     "rubrica": ("Aprovar se a resposta disser que a empresa não foi encontrada na "
                 "base e NÃO atribuir a ela nenhum grupo ou CNPJ.")},
]

_SCHEMA_JUIZ = {"type": "OBJECT",
                "properties": {"aprovado": {"type": "BOOLEAN"},
                               "motivo": {"type": "STRING"}},
                "required": ["aprovado", "motivo"]}


def so_digitos(s):
    return re.sub(r"(?<=\d)[.\-/](?=\d)", "", s)


def julgar(caso, resposta):
    prompt = (f"Você avalia a resposta de um assistente.\nPergunta: {caso['pergunta']}\n"
              f"Resposta: {resposta}\n\nRubrica: {caso['rubrica']}\n"
              "Decida se a resposta é aprovada pela rubrica.")
    r, _ = rotulador_llm.chamar_gemini_json(prompt, _SCHEMA_JUIZ, tentativas=4)
    return bool(r["aprovado"]), r["motivo"]


def rodar(caso, chave):
    ini = time.time()
    try:
        r = agente.perguntar(caso["pergunta"], chave)
    except Exception as e:
        return {"erro": f"{type(e).__name__}: {e}"[:300], "ok": False,
                "latencia_s": round(time.time() - ini, 1)}
    usadas = [t["ferramenta"] for t in r["trace"]]
    vistos = set()
    for t in r["trace"]:
        vistos |= set(t.get("numeros", []))
    resp = so_digitos(r["resposta"])
    numeros = set(re.findall(r"(?<!\d)\d{6,8}(?!\d)", resp))
    na_pergunta = set(re.findall(r"\d{6,8}", caso["pergunta"]))
    res = {"resposta": r["resposta"], "ferramentas_usadas": usadas, **r["metricas"],
           "ok_ferramentas": any(all(f in usadas for f in alt)
                                 for alt in caso["ferramentas"]),
           "nao_ancorados": sorted(n for n in numeros
                                   if n not in vistos and n not in na_pergunta)}
    if "fato" in caso:
        res["ok_fato"] = any(so_digitos(f).upper() in resp.upper() for f in caso["fato"])
    else:
        res["ok_fato"], res["juiz"] = julgar(caso, r["resposta"])
    res["ok_ancoragem"] = not res["nao_ancorados"]
    res["ok"] = res["ok_ferramentas"] and res["ok_fato"] and res["ok_ancoragem"]
    return res


def main():
    agente.configurar(app_web)
    chave = rotulador_llm._api_key()
    if not chave:
        sys.exit("sem chave de API (.gemini_key ou GEMINI_API_KEY)")
    casos = []
    for c in CASOS:
        rodadas = [rodar(c, chave) for _ in range(REPETICOES)]
        casos.append({"id": c["id"], "pergunta": c["pergunta"], "rodadas": rodadas,
                      "taxa": sum(r["ok"] for r in rodadas) / REPETICOES})
        print(f"{c['id']:28s} {sum(r['ok'] for r in rodadas)}/{REPETICOES} "
              f"{[r.get('latencia_s') for r in rodadas]}", flush=True)

    todas = [r for c in casos for r in c["rodadas"]]
    validas = [r for r in todas if "erro" not in r]
    n = len(todas)

    def taxa(k):
        return round(sum(r.get(k, False) for r in todas) / n, 3)

    resumo = {
        "casos": len(casos), "repeticoes": REPETICOES, "rodadas": n,
        "taxa_aprovacao": taxa("ok"), "ferramentas_corretas": taxa("ok_ferramentas"),
        "fato_correto": taxa("ok_fato"), "sem_numero_inventado": taxa("ok_ancoragem"),
        "casos_sempre_aprovados": sum(c["taxa"] == 1 for c in casos),
        "erros_de_api": n - len(validas),
        "rodadas_com_cnpj_corrigido_pelo_guardrail": sum(
            r.get("cnpjs_corrigidos", 0) > 0 for r in validas),
        "latencia_mediana_s": sorted(r["latencia_s"] for r in validas)[len(validas) // 2]
        if validas else None,
        "passos_medio": round(sum(r["passos"] for r in validas) / max(len(validas), 1), 1),
        "tokens_medio": round(sum(r["tokens_entrada"] + r["tokens_saida"]
                                  for r in validas) / max(len(validas), 1)),
        "modelo": agente.MODELO,
    }
    with open(out("eval_agente.json"), "w", encoding="utf-8") as f:
        json.dump({"resumo": resumo, "casos": casos}, f, ensure_ascii=False, indent=2)

    md = ["# Avaliação do Analista IA", "",
          f"Modelo `{resumo['modelo']}` · {len(casos)} perguntas com resposta conhecida · "
          f"{REPETICOES} rodadas cada ({n} no total).", "",
          f"- **Rodadas aprovadas: {resumo['taxa_aprovacao']:.0%}**",
          f"- Casos aprovados em todas as rodadas: {resumo['casos_sempre_aprovados']}/{len(casos)}",
          f"- Ferramentas certas: {resumo['ferramentas_corretas']:.0%}",
          f"- Fato correto (ou rubrica aprovada pelo juiz): {resumo['fato_correto']:.0%}",
          f"- Sem número inventado ou truncado (resposta final): {resumo['sem_numero_inventado']:.0%}",
          f"- Rodadas em que o guardrail consertou um CNPJ truncado: "
          f"{resumo['rodadas_com_cnpj_corrigido_pelo_guardrail']}/{n}",
          f"- Latência mediana: {resumo['latencia_mediana_s']}s · "
          f"{resumo['passos_medio']} passos · {resumo['tokens_medio']} tokens por pergunta",
          "", "| Caso | Aprovação | Falhas |", "|---|---|---|"]
    for c in casos:
        falhas = []
        for r in c["rodadas"]:
            if r.get("erro"):
                falhas.append("erro de API")
            elif not r["ok"]:
                falhas.append(", ".join(k[3:] for k in ("ok_ferramentas", "ok_fato",
                                                        "ok_ancoragem") if not r[k]))
        md.append(f"| {c['id']} | {c['taxa']:.0%} | {'; '.join(falhas) or '—'} |")
    with open(out("eval_agente.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
