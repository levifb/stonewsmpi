# Grupos Econômicos via Grafo Societário

Detecção de **grupos econômicos** a partir da rede de sócios do CNPJ (dados
públicos da Receita Federal), com uma camada de **LLM** para rotular, avaliar e
consultar os grupos.

A ideia central: o peso de uma ligação não mede a "importância" da pessoa, e sim
**a probabilidade de duas empresas pertencerem ao mesmo grupo**. Um sócio-fundador
compartilhado vale muito; um procurador ou contador compartilhado, quase nada.

Escala: **5,7M empresas · 7,6M pessoas · 9,2M vínculos → ~630 mil grupos**.

## O que tem aqui

| Peça | O que faz | Onde |
|---|---|---|
| Pipeline de grafo | grafo bipartido pessoa↔empresa → projeção empresa↔empresa (IDF + cap de hub) → Louvain | `src/` etapas 0–3 |
| Rotulador de grupos (LLM) | marca comum + setor real de cada grupo, saída estruturada, cache | `src/rotulador_llm.py` |
| **Conjunto de avaliação** | 1.750 pares estratificados rotulados pelo Gemini como anotador ("mesmo grupo?") | `src/rotular_pares.py` |
| **Modelo de arestas** | gradient boosting que aprende P(mesmo grupo) e substitui os pesos manuais | `src/modelo_arestas.py` |
| **Curva de operação** | precisão × recall da clusterização, regra manual vs modelo | `src/curva_operacao.py` |
| **Analista IA** | agente com *function calling* que responde perguntas sobre o grafo | `web/agente.py` |
| **Avaliação do agente** | perguntas com resposta conhecida, 3 rodadas, checagem de alucinação + LLM-juiz | `tests/eval_agente.py` |
| App web | busca por CNPJ, grafo interativo, rótulo do grupo, painel do Analista IA | `web/app_web.py` |

## Pipeline

| Etapa | Script | Saída (`output/`) |
|-------|--------|-------|
| 0. Baixar dados da RFB | `src/dadosstone.py` | `dados_brutos/` |
| 1. Grafo bipartido pessoa↔empresa (peso por papel) | `src/grafo_bipartido.py` | `arestas.csv` |
| 2. Projeção empresa↔empresa (IDF + cap de hub) | `src/projecao_empresas.py` | `grafo_empresas.csv` |
| 3. Corte de arestas fracas + Louvain | `src/clusters.py` | `clusters_empresas.csv` |
| 4. Cadastro das empresas | `src/enriquecer_*.py` | `empresas_info.csv`, `estabelecimentos_info.csv` |
| 5. Pares candidatos + features | `src/pares_features.py` | `pares_features.parquet` |
| 6. Rotulagem LLM dos pares | `src/rotular_pares.py` | `pares_rotulados.parquet` |
| 7. Modelo + avaliação | `src/modelo_arestas.py`, `src/curva_operacao.py` | `avaliacao.md`, `curva_operacao.json` |

```
peso(A, B) = Σ  w_papel(p,A) · w_papel(p,B) · especificidade(p)
          p em comum
especificidade(p) = 1 / log2(1 + grau(p))      # IDF: penaliza hubs
```

Controles de ruído: **cap de hub** (pessoa com > 25 empresas não gera pares) e
**corte de arestas fracas** (peso < 0,10) antes do Louvain. O Louvain usa semente
fixa: o mesmo grafo dá sempre os mesmos grupos.

## Avaliação: como saber se os grupos estão certos

Não existe gabarito público de grupos econômicos. Por isso o projeto **constrói
um conjunto de avaliação**:

1. **Pares candidatos** (`pares_features.py`): todo par de empresas que divide uma
   pessoa ou tem participação direta, **inclusive os que a regra atual descarta**
   (2,9M pares, cada um com 22 features de grafo e de cadastro).
2. **Amostra estratificada** em 7 faixas (ligação forte, média, fraca, cortada por
   hub, cortada por peso, entre grupos, participação direta), 250 pares em cada.
   Uma amostra aleatória quase só teria casos óbvios, porque 80% das ligações são
   fortes. Cada par carrega o peso do seu estrato, e as métricas são reponderadas
   para a população.
3. **LLM como anotador** (`rotular_pares.py`): o Gemini recebe a ficha do par
   (cadastro das duas empresas, pessoas em comum com papel e em quantas empresas
   cada uma aparece) e responde *sim / não / incerto*, com saída estruturada, 10
   pares por chamada e retomada automática após falhas.
4. **Revisão humana às cegas** (`output/revisao_humana.csv` + `src/concordancia.py`):
   60 pares sem a resposta do LLM, para medir a concordância humano × LLM (kappa).

### Resultados (validação cruzada em 5 folds, GroupKFold)

**Ligação**: o modelo separa ligação real de espúria melhor que o peso manual.

| | ROC-AUC |
|---|---|
| Peso manual (`w_papel` + IDF) | 0,742 |
| Modelo de arestas | **0,804** (+0,062, IC 95% +0,025 a +0,098) |

As features mais usadas pelo modelo são o próprio peso manual, a similaridade de
nome, a participação direta, o capital e o mesmo município/CNAE.

**Clusterização**: o ganho na ligação **não chega aos grupos**.

![curva](viz/avaliacao_fig/curva_operacao.png)

| Método | Precisão | Recall | F1 |
|---|---|---|---|
| Ligar tudo (componentes conexas) | 72,8% | 100% | 84,2% |
| Regra manual, corte 0,10 (hoje) | 74,5% | 97,3% | 84,4% |
| Regra manual, corte 0,30 | **79,1%** | 91,9% | **85,0%** |
| Modelo + Louvain (limiar 0,5) | 77,1% | 93,8% | 84,6% |

O que isso mostra:

- **O gargalo é a transitividade, não o peso da ligação.** O Louvain junta empresas
  por caminhos indiretos: 74% dos pares cuja ligação a regra corta acabam no mesmo
  grupo mesmo assim. Testei três formas de passar o modelo ao Louvain (peso = p,
  logit(p), e modelo filtrando com peso manual) e as três ficam na mesma curva.
- **O corte atual (0,10) está frouxo.** Subir para 0,30 troca 5 pontos de recall
  por 4,6 de precisão. A diferença de F1 não é significativa (+0,6 ponto, IC
  −0,6 a +2,1), então a escolha depende do uso: para medir exposição de crédito
  (não deixar empresa ligada de fora) o recall pesa mais; para prospecção, a
  precisão.
- **Tamanho do efeito detectável:** com 1.266 pares decididos, a avaliação só
  detecta diferenças de F1 a partir de uns 2 pontos. Para ir além é preciso mais
  rótulos, de preferência nos estratos difíceis.

Detalhes em [`output/avaliacao.md`](output/avaliacao.md). A versão em que os
"incertos" contam como "não" (critério conservador de crédito) está em
[`output/avaliacao_incerto_nao.md`](output/avaliacao_incerto_nao.md) e chega às
mesmas conclusões.

## Analista IA

Agente com *function calling* (Gemini) sobre o banco da versão web. Quatro
ferramentas: `buscar_empresas`, `resumo_grupo`, `explicar_ligacao` e
`filtrar_grupo`. O modelo decide quais consultas fazer e responde citando CNPJs.
Cada resposta volta com o trace (ferramenta, argumentos, tempo) e as métricas
(passos, tokens, latência).

```bash
LLM_OFFLINE=0 python web/app_web.py      # painel "🤖 Perguntar à IA" na página
python -X utf8 web/agente.py "Como a Catagua Construtora se liga à Castelli?"
```

**Guardrails**: limite de passos, limite de perguntas por hora, no máximo 2 em
paralelo, desligado por padrão em produção (`LLM_OFFLINE=1`), e correção
pós-geração de CNPJ truncado (o modelo às vezes escreve "6038310" no lugar de
60383106; a avaliação pegou isso).

**Avaliação** (`tests/eval_agente.py`): 10 perguntas com resposta conhecida, 3
rodadas cada. Checa se as ferramentas certas foram usadas, se o fato esperado
está na resposta (ou se a rubrica foi aprovada por um LLM-juiz, nos casos de
recusa e de exagero) e se **todo número citado veio de uma ferramenta**
(alucinação). Resultado em [`output/eval_agente.md`](output/eval_agente.md).

| Métrica (30 rodadas) | Resultado |
|---|---|
| Rodadas aprovadas | **97%** (9 de 10 casos em todas as rodadas) |
| Ferramentas certas | 100% |
| Fato correto / rubrica aprovada | 100% |
| Sem número inventado ou truncado | 97% |
| Latência mediana | 16 s · 2,5 passos · ~3.400 tokens por pergunta |

A única falha foi um CNPJ truncado. A correção pós-geração foi criada depois dessa
rodada, por causa dela (está coberta por teste unitário); falta rodar a avaliação
de novo com ela ativa.

A própria avaliação também foi corrigida duas vezes, e o histórico está no topo
de `tests/eval_agente.py`. A v1 exigia um único caminho de ferramentas e reprovava
respostas certas. A v2 procurava frases fixas e não reconhecia CNPJ com pontos.
O número de grupo (6 dígitos) também era contado como alucinação.

## Como rodar

```bash
pip install -r requirements.txt
python src/dadosstone.py              # baixa os dados (vários GB)
python src/grafo_bipartido.py         # etapa 1
python src/projecao_empresas.py       # etapa 2
python src/clusters.py                # etapa 3
python src/enriquecer_empresas.py && python src/enriquecer_estabelecimentos.py
python src/pares_features.py          # pares candidatos (~2 min)
python -X utf8 src/rotular_pares.py   # rotulagem LLM (~12 min, cota gratuita)
python -X utf8 src/modelo_arestas.py  # modelo + avaliação (~3 min)
python -X utf8 src/curva_operacao.py  # curva precisão × recall (~15 min)
python -m pytest tests -q             # testes unitários (sem dados nem API)
```

A chave do Gemini vai em `GEMINI_API_KEY` ou num arquivo `.gemini_key` na raiz
(ignorado pelo git). Sem chave, o rotulador cai numa heurística e o app funciona
normalmente.

### Botões de calibração

1. `RESOLUCAO` (`clusters.py`): quebra ou funde comunidades.
2. `MIN_PESO_ARESTA` (`projecao_empresas.py`): dureza do corte de ruído (ver a curva acima).
3. `CAP_GRAU` (`projecao_empresas.py`): tolerância a pessoas com muitas empresas.
4. `w_papel` (`pesos.py`): a régua de força por tipo de vínculo.

## Limitações conhecidas

- O rótulo de referência é de um LLM. A revisão humana às cegas mede quanto
  confiar nele, mas ainda não foi feita.
- 28% dos pares saíram "incerto", quase sempre administradores profissionais em
  comum sem outro indício. É ambiguidade real da tarefa, não falha do prompt.
- O universo de pares cobre só as ~2M empresas que já têm cadastro enriquecido.
- O nome do sócio vem mascarado pela Receita (`***349729**`), então homônimos com
  os mesmos dígitos visíveis viram a mesma pessoa.

> Os dados brutos e os arquivos grandes gerados estão no `.gitignore`. Os rótulos
> pagos do LLM (`output/pares_llm.jsonl`, `web/grupos_llm.json`) e os resultados
> de avaliação estão versionados.
