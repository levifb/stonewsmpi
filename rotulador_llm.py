# -*- coding: utf-8 -*-
"""
Rotulador de grupos econômicos com LLM (atende ao edital: padronização de marca +
categorização semântica).

Por grupo, produz: {nome_grupo, setor_real, fonte}.
  - nome_grupo  : a marca/nome comum do grupo (padronização)
  - setor_real  : a atividade real inferida, além do CNAE estático (cat. semântica)

Usa a API do Google Gemini (tier gratuito) se GEMINI_API_KEY (ou GOOGLE_API_KEY)
estiver definida; caso contrário cai numa HEURÍSTICA (mock), para o app funcionar e
ser testado sem custo. Basta definir a key depois que vira LLM de verdade.
"""

import os
import re
import json
from collections import Counter

CACHE_FILE = "grupos_llm.json"
MODELO = "gemini-2.5-flash"   # com cota no tier gratuito desta conta; ajustável
MAX_EMPRESAS = 30

# palavras genéricas/societárias que não são "marca"
_STOP = {
    "LTDA", "LTDA.", "SA", "S/A", "S.A", "S.A.", "EIRELI", "ME", "EPP", "MEI",
    "EMPRESA", "EMPRESARIAL", "EMPREENDIMENTOS", "EMPREENDIMENTO", "PARTICIPACOES",
    "PARTICIPACAO", "HOLDING", "HOLDINGS", "COMERCIO", "COMERCIAL", "SERVICOS",
    "SERVICO", "INDUSTRIA", "INDUSTRIAL", "E", "DE", "DO", "DA", "DOS", "DAS", "&",
    "DISTRIBUIDORA", "IMPORTACAO", "EXPORTACAO", "BRASIL", "NACIONAL", "GRUPO",
    "INVESTIMENTOS", "ADMINISTRACAO", "ADMINISTRADORA", "CONSULTORIA", "GESTAO",
    "REPRESENTACOES", "REPRESENTACAO", "SPE", "INCORPORADORA", "INCORPORACAO",
    "CIA", "COMPANHIA", "NEGOCIOS", "PATRIMONIAL", "PATRIMONIO", "ASSOCIACAO",
    "CONDOMINIO", "SOCIEDADE", "LIMITADA", "ANONIMA", "FECHADA",
}

_cache = {}


def _api_key():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if k:
        return k.strip()
    # fallback: arquivo local .gemini_key (gitignored), p/ não expor a chave
    try:
        with open(".gemini_key", encoding="utf-8") as f:
            return f.read().strip() or None
    except FileNotFoundError:
        return None


def _load_cache():
    global _cache
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, encoding="utf-8") as f:
                _cache = json.load(f)
        except Exception:
            _cache = {}
    return _cache


def _save_cache():
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_cache, f, ensure_ascii=False)
    except Exception:
        pass


_load_cache()


def _tokens(s):
    s = re.sub(r"[^A-Za-zÀ-ÿ0-9 ]", " ", (s or "").upper())
    return [t for t in s.split() if len(t) >= 3 and t not in _STOP]


def _heuristica(empresas):
    """Mock sem custo: marca = token mais comum (>=2 empresas); setor = CNAE dominante."""
    cont = Counter()
    for e in empresas:
        for t in set(_tokens(e.get("razao", "")) + _tokens(e.get("fantasia", ""))):
            cont[t] += 1
    if cont and cont.most_common(1)[0][1] >= 2:
        nome = cont.most_common(1)[0][0].title()
    else:
        nome = "(grupo diversificado — sem marca única)"
    setores = Counter(e.get("cnae_nome", "") for e in empresas if e.get("cnae_nome"))
    setor = setores.most_common(1)[0][0] if setores else "—"
    return {"nome_grupo": nome, "setor_real": setor, "fonte": "heurística"}


def _prompt(empresas):
    linhas = "\n".join(
        f"- {e.get('razao', '')} | {e.get('fantasia', '')} | {e.get('cnae_nome', '')}"
        for e in empresas)
    return (
        "Você analisa um grupo econômico brasileiro a partir das empresas abaixo, "
        "no formato 'razão social | nome fantasia | CNAE':\n\n"
        f"{linhas}\n\n"
        "Tarefas:\n"
        "1) Identifique a MARCA ou nome comum do grupo (padronização). Se for um "
        "portfólio diversificado sem marca única, diga isso.\n"
        "2) Infira o SETOR real de atuação, indo além do CNAE estático.\n\n"
        "Responda APENAS com JSON, sem texto extra:\n"
        '{"nome_grupo": "...", "setor_real": "...", '
        '"confianca": "alta|media|baixa", "justificativa": "..."}'
    )


def _gemini(empresas):
    """Rotulagem real via Google Gemini. Requer GEMINI_API_KEY/GOOGLE_API_KEY.
    Tenta algumas vezes (erros 5xx do Gemini são transitórios)."""
    import time
    from google import genai
    client = genai.Client(api_key=_api_key())
    ultimo = None
    for tentativa in range(3):
        try:
            resp = client.models.generate_content(model=MODELO, contents=_prompt(empresas))
            txt = resp.text or ""
            m = re.search(r"\{.*\}", txt, re.S)
            data = json.loads(m.group(0)) if m else {}
            return {"nome_grupo": data.get("nome_grupo", "—"),
                    "setor_real": data.get("setor_real", "—"),
                    "fonte": "IA (Gemini)",
                    "confianca": data.get("confianca", ""),
                    "justificativa": data.get("justificativa", "")}
        except Exception as e:
            ultimo = e
            time.sleep(1.5 * (tentativa + 1))
    raise ultimo


def rotular_grupo(cluster_id, empresas):
    """Rotula um grupo (com cache). empresas: lista de {razao, fantasia, cnae_nome}."""
    cid = str(cluster_id)
    if cid in _cache:
        return _cache[cid]
    if _api_key():
        try:
            r = _gemini(empresas[:MAX_EMPRESAS])   # LLM: só as mais representativas
        except Exception as ex:
            r = _heuristica(empresas)
            r["fonte"] = f"heurística (falha IA: {type(ex).__name__})"
    else:
        r = _heuristica(empresas)
    # não cacheia falha transitória de IA (pra tentar de novo na próxima)
    if "falha" not in r["fonte"]:
        _cache[cid] = r
        _save_cache()
    return r
