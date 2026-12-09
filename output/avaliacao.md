# Avaliação — regra manual vs. modelo de arestas

1266 pares rotulados pelo Gemini (amostra estratificada, 484 'incerto' descartados). Métricas reponderadas para a população de pares candidatos; validação cruzada em 5 folds (GroupKFold).

## Clusterização: "mesmo cluster" acerta "mesmo grupo"?

| Método | Precisão | Recall | F1 |
|---|---|---|---|
| Componentes conexas (todas as ligações) | 72.8% | 100.0% | 84.2% |
| Regra manual + Louvain (hoje) | 74.5% | 97.3% | 84.4% |
| Modelo + Louvain | 77.1% | 93.8% | 84.6% |

### Só os casos difíceis (775 pares: ligações fracas, médias, cortadas e entre grupos)

| Método | Precisão | Recall | F1 |
|---|---|---|---|
| Componentes conexas | 66.2% | 100.0% | 79.7% |
| Regra manual + Louvain (hoje) | 68.0% | 96.7% | 79.9% |
| Modelo + Louvain | 70.7% | 91.6% | 79.8% |

### A diferença é real? (bootstrap, 1000 reamostragens, IC 95%)

- AUC da aresta, modelo − regra: **+0.062** (IC 95%: +0.025 a +0.098) ✅ significativo
- F1 de cluster, modelo − regra: **+0.002** (IC 95%: -0.014 a +0.018) — inclui zero
- F1 de cluster nos difíceis, modelo − regra: **-0.000** (IC 95%: -0.023 a +0.022) — inclui zero

## Aresta: separar ligação real de ligação espúria

ROC-AUC do peso manual: **0.742** · do modelo: **0.804**

## Por estrato (acerto na amostra)

| Estrato | n | % sim | Regra atual | Modelo |
|---|---|---|---|---|
| aresta_forte | 242 | 98% | 98% | 98% |
| aresta_fraca | 152 | 59% | 59% | 66% |
| aresta_media | 204 | 78% | 78% | 77% |
| cortado_fraco | 142 | 41% | 49% | 53% |
| cortado_hub | 144 | 49% | 58% | 55% |
| direta | 249 | 100% | 98% | 100% |
| entre_grupos | 133 | 44% | 59% | 65% |

## O que o modelo mais usa (queda de AUC ao embaralhar)

- `peso_atual`: 0.146
- `jaccard_nome`: 0.069
- `n_diretas`: 0.055
- `log_razao_capital`: 0.053
- `log_capital_min`: 0.050
- `mesmo_municipio`: 0.021
- `mesma_divisao_cnae`: 0.020
- `max_grau`: 0.012
- `min_grau`: 0.011
- `mesmo_endereco`: 0.009
- `mesmo_porte`: 0.008
- `peso_pessoas`: 0.007

## Efeito no grafo

- Hoje: 2,329,524 arestas, 625,454 grupos, maior com 16,371 empresas
- Modelo: 1,981,747 arestas, 556,981 grupos, maior com 14,684 empresas
- Ligações que a regra cortava e o modelo recuperou: 220,598
- Ligações que a regra mantinha e o modelo removeu: 568,375
