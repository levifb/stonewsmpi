# Avaliação — regra manual vs. modelo de arestas

1750 pares rotulados pelo Gemini (amostra estratificada, 484 'incerto' tratados como não). Métricas reponderadas para a população de pares candidatos; validação cruzada em 5 folds (GroupKFold).

## Clusterização: "mesmo cluster" acerta "mesmo grupo"?

| Método | Precisão | Recall | F1 |
|---|---|---|---|
| Componentes conexas (todas as ligações) | 53.2% | 100.0% | 69.5% |
| Regra manual + Louvain (hoje) | 55.1% | 97.3% | 70.3% |
| Modelo + Louvain | 61.8% | 85.1% | 71.5% |

### Só os casos difíceis (1250 pares: ligações fracas, médias, cortadas e entre grupos)

| Método | Precisão | Recall | F1 |
|---|---|---|---|
| Componentes conexas | 45.5% | 100.0% | 62.5% |
| Regra manual + Louvain (hoje) | 47.2% | 96.7% | 63.4% |
| Modelo + Louvain | 52.7% | 79.5% | 63.4% |

### A diferença é real? (bootstrap, 1000 reamostragens, IC 95%)

- AUC da aresta, modelo − regra: **+0.056** (IC 95%: +0.027 a +0.083) ✅ significativo
- F1 de cluster, modelo − regra: **+0.012** (IC 95%: -0.011 a +0.037) — inclui zero
- F1 de cluster nos difíceis, modelo − regra: **-0.001** (IC 95%: -0.030 a +0.030) — inclui zero

## Aresta: separar ligação real de ligação espúria

ROC-AUC do peso manual: **0.756** · do modelo: **0.813**

## Por estrato (acerto na amostra)

| Estrato | n | % sim | Regra atual | Modelo |
|---|---|---|---|---|
| aresta_forte | 250 | 95% | 95% | 95% |
| aresta_fraca | 250 | 36% | 36% | 60% |
| aresta_media | 250 | 64% | 64% | 66% |
| cortado_fraco | 250 | 23% | 34% | 49% |
| cortado_hub | 250 | 28% | 45% | 40% |
| direta | 250 | 100% | 98% | 100% |
| entre_grupos | 250 | 24% | 69% | 62% |

## O que o modelo mais usa (queda de AUC ao embaralhar)

- `peso_atual`: 0.171
- `jaccard_nome`: 0.064
- `log_razao_capital`: 0.063
- `log_capital_min`: 0.061
- `min_grau`: 0.032
- `n_diretas`: 0.030
- `mesmo_municipio`: 0.026
- `mesmo_endereco`: 0.019
- `n_pessoas`: 0.018
- `peso_pessoas`: 0.017
- `max_grau`: 0.015
- `mesma_divisao_cnae`: 0.013

## Efeito no grafo

- Hoje: 2,329,524 arestas, 625,454 grupos, maior com 16,371 empresas
- Modelo: 1,478,025 arestas, 534,984 grupos, maior com 11,298 empresas
- Ligações que a regra cortava e o modelo recuperou: 94,999
- Ligações que a regra mantinha e o modelo removeu: 946,498
