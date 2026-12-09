"""
Testes rapidos (sem dados reais nem API): pesos, formula da projecao, metricas
reponderadas, Louvain deterministico e rotulador sem chave.

    python -m pytest tests -q
"""

import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pesos  # noqa: E402
import modelo_arestas as ma  # noqa: E402
import rotular_pares as rp  # noqa: E402
import rotulador_llm  # noqa: E402


def test_w_papel_ordem_e_desconhecido():
    assert pesos.w_papel("49") == 1.0            # socio-administrador
    assert pesos.w_papel("10") == 0.60           # diretor
    assert pesos.w_papel("17") == 0.05           # procurador
    assert pesos.w_papel("XX") == pesos.W_PADRAO
    assert pesos.w_papel(None) == pesos.W_PADRAO


def test_especificidade_bate_com_a_projecao():
    # dois donos com 2 empresas cada: 1*1/log2(3) por pessoa
    esperado = 2 * (1.0 / math.log2(3))
    p = pd.DataFrame({"a": [1, 1], "b": [2, 2], "wa": [1.0, 1.0],
                      "wb": [1.0, 1.0], "grau": [2, 2]})
    from pares_features import agregar_pessoas
    r = agregar_pessoas(p).iloc[0]
    assert r["peso_pessoas"] == pytest.approx(esperado)
    assert r["n_dono_dono"] == 2 and r["n_via_hub"] == 0


def test_hub_nao_entra_no_peso_atual():
    from pares_features import agregar_pessoas, CAP_ATUAL
    p = pd.DataFrame({"a": [1], "b": [2], "wa": [1.0], "wb": [1.0],
                      "grau": [CAP_ATUAL + 1]})
    r = agregar_pessoas(p).iloc[0]
    assert r["peso_pessoas"] == 0 and r["n_via_hub"] == 1


def test_metricas_reponderadas():
    y = [1, 1, 0, 0]
    pred = [1, 0, 1, 0]
    m = ma.metricas(y, pred, [1, 1, 1, 1])
    assert m["precisao"] == 0.5 and m["recall"] == 0.5
    # o falso positivo pesa 3x: precisao cai para 1/4
    m = ma.metricas(y, pred, [1, 1, 3, 1])
    assert m["precisao"] == 0.25 and m["recall"] == 0.5


def test_louvain_deterministico_e_mesmo_cluster():
    # dois triangulos ligados por uma ponte fraca
    a = np.array([1, 1, 2, 4, 4, 5, 3])
    b = np.array([2, 3, 3, 5, 6, 6, 4])
    w = np.array([1, 1, 1, 1, 1, 1, 0.01])
    m1, m2 = ma.louvain(a, b, w), ma.louvain(a, b, w)
    assert (m1 == m2).all()
    s = ma.mesmo_cluster(m1, np.array([1, 1, 99]), np.array([2, 4, 99]))
    assert s.tolist() == [True, False, False]   # 99 nao esta no grafo


def test_estratos_cobrem_todos_os_casos():
    df = pd.DataFrame({
        "aresta_atual": [0, 0, 1, 1, 1, 1, 1],
        "n_via_hub":    [1, 0, 0, 0, 0, 0, 0],
        "n_diretas":    [0, 0, 1, 0, 0, 0, 0],
        "cluster_a":    [1, 1, 1, 1, 1, 1, 1],
        "cluster_b":    [1, 1, 1, 2, 1, 1, 1],
        "peso_atual":   [0, 0.05, 2, 0.5, 0.2, 0.5, 0.9]})
    assert rp.estrato(df).tolist() == [
        "cortado_hub", "cortado_fraco", "direta", "entre_grupos",
        "aresta_fraca", "aresta_media", "aresta_forte"]


def test_rotulador_sem_chave_cai_na_heuristica(monkeypatch, tmp_path):
    monkeypatch.setattr(rotulador_llm, "_api_key", lambda: None)
    monkeypatch.setattr(rotulador_llm, "CACHE_FILE", str(tmp_path / "c.json"))
    monkeypatch.setattr(rotulador_llm, "_cache", {})
    emp = [{"razao": "PADARIA PAO DOURADO LTDA", "fantasia": "", "cnae_nome": "Padaria"},
           {"razao": "PAO DOURADO ALIMENTOS LTDA", "fantasia": "", "cnae_nome": "Padaria"}]
    r = rotulador_llm.rotular_grupo("t1", emp)
    assert r["fonte"] == "heurística"
    assert "Dourado" in r["nome_grupo"]
    assert r["setor_real"] == "Padaria"


def test_heuristica_nao_vai_para_o_disco(monkeypatch, tmp_path):
    arq = tmp_path / "c.json"
    monkeypatch.setattr(rotulador_llm, "_api_key", lambda: None)
    monkeypatch.setattr(rotulador_llm, "CACHE_FILE", str(arq))
    monkeypatch.setattr(rotulador_llm, "_cache", {})
    rotulador_llm.rotular_grupo("t2", [{"razao": "X LTDA", "fantasia": "", "cnae_nome": ""}])
    assert "t2" in rotulador_llm._cache and not arq.exists()


def test_guardrail_conserta_cnpj_truncado():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web"))
    import agente
    trace = [{"numeros": ["60383106", "14950590", "111526", "1000000"]},
             {"numeros": ["12345678", "12345699"]}]
    txt, corr = agente.corrigir_cnpjs(
        "Telesisan (6038310) e Medshore (1495059), grupo 111526, capital 1000000, "
        "ambiguo 123456", trace)
    assert "60383106" in txt and "14950590" in txt
    assert "grupo 111526" in txt and "capital 1000000" in txt   # vistos: intocados
    assert "ambiguo 123456" in txt                              # 2 candidatos: nao troca
    assert corr == [("6038310", "60383106"), ("1495059", "14950590")]
