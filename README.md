# Grupos Econômicos via Grafo Societário

Detecção de **grupos econômicos** a partir da rede de sócios do CNPJ (dados
públicos da Receita Federal). A ideia central: o peso de uma ligação não mede a
"importância" da pessoa, e sim **a probabilidade de duas empresas pertencerem ao
mesmo grupo** — um sócio/fundador compartilhado vale muito; um procurador ou
contador compartilhado, quase nada.

Escala dos dados: **5,7M empresas · 7,6M pessoas · 9,2M vínculos** →
**~626 mil clusters** (grupos econômicos).

## Pipeline

| Etapa | Script | Saída |
|-------|--------|-------|
| 0. Baixar dados da RFB | `dadosstone.py` | `dados_brutos/` |
| 1. Grafo bipartido pessoa↔empresa (com peso por papel) | `grafo_bipartido.py` | `arestas.csv`, `adj_*.jsonl` |
| 2. Projeção empresa↔empresa (IDF + cap de hub) | `projecao_empresas.py` | `grafo_empresas.csv` |
| 3. Corte de arestas fracas + Louvain | `clusters.py` | `clusters_empresas.csv` |

`pesos.py` guarda a tabela **não-linear** `w_papel` (1.0 propriedade → 0.05 ruído).

### Fórmula da projeção

```
peso(A, B) = Σ  w_papel(p,A) · w_papel(p,B) · especificidade(p)
          p em comum

especificidade(p) = 1 / log2(1 + grau(p))   # termo IDF: penaliza hubs
```

Dois controles de ruído: **cap de hub** (pessoas com grau > 25 não geram pares) e
**corte de arestas fracas** (peso < 0,10) antes do Louvain.

## Como rodar

```bash
pip install pandas python-igraph
python dadosstone.py          # baixa os dados (~vários GB)
python grafo_bipartido.py     # etapa 1
python projecao_empresas.py   # etapa 2
python clusters.py            # etapa 3
```

### Botões de calibração

1. `RESOLUCAO` (`clusters.py`) — quebra/funde comunidades.
2. `MIN_PESO_ARESTA` (`projecao_empresas.py`) — dureza do corte de ruído.
3. `CAP_GRAU` (`projecao_empresas.py`) — tolerância a pessoas multi-empresa.
4. `w_papel` (`pesos.py`) — a régua de força por tipo de vínculo.

## Apresentação

`Stone_Grupos_Economicos.pptx` — deck explicando a ideia e os resultados
(gerado por `gerar_apresentacao.py`).

> Os dados brutos e os arquivos gerados (centenas de MB) estão no `.gitignore`;
> rode o pipeline para reproduzi-los.
