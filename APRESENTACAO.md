# Roteiro da apresentação (iFood GenAI 2027, AI Engineer)

Uns 25 minutos de fala, o resto para perguntas. Cada seção abaixo é um ou dois
slides. Os números vêm de `output/avaliacao.md`, `output/curva_operacao.json` e
`output/eval_agente.md`.

## 1. Contexto e problema (3 min)

Quem dá crédito para uma empresa precisa saber de quem ela é. Duas padarias com
razões sociais diferentes podem ser do mesmo dono, e se uma quebra a outra
costuma ir junto. Ninguém declara "somos um grupo": a ligação está espalhada na
base de sócios da Receita.

O objetivo foi reconstruir os grupos a partir dos dados públicos do CNPJ: 5,7
milhões de empresas, 7,6 milhões de pessoas, 9,2 milhões de vínculos.

Exemplo para abrir: Catagua Construtora, Castelli Empreendimentos e Jardim Ouro
Fino. Os nomes não têm nada em comum, então busca por nome nunca acharia. O grafo
de sócios acha.

## 2. Abordagem e decisões (6 min)

**Grafo.** Pessoa ↔ empresa, projetado em empresa ↔ empresa. A decisão central
foi o que o peso da ligação significa. Ele não mede a importância da pessoa, e
sim a chance de as duas empresas serem do mesmo dono. Por isso:

- o peso por papel não é linear: dono vale 1,0, diretor 0,6, procurador 0,05;
- um termo de IDF penaliza quem aparece em muitas empresas (contador, despachante);
- pessoa com mais de 25 empresas não gera ligação (cap de hub);
- uma ligação com peso abaixo de 0,10 é cortada antes do Louvain.

**Alternativas que considerei.** Componentes conexas puras juntam tudo num blob
gigante. Embeddings (node2vec) mais clustering jogariam fora justamente a
estrutura do grafo, que é a melhor informação que eu tenho. Fiquei com Louvain,
que escala para milhões de nós com o igraph.

**Onde entra a IA generativa**, em três papéis diferentes:

1. rotular cada grupo (marca comum e setor real, além do CNAE);
2. **servir de anotador** para eu conseguir avaliar o próprio clustering;
3. um agente com function calling para consultar os grupos em português.

## 3. Implementação e desafios (6 min)

**Desafio 1: não existe gabarito.** Esse foi o problema mais interessante. Montei
um conjunto de avaliação:

- 2,9 milhões de pares candidatos, incluindo os que a minha regra descarta;
- amostra estratificada em 7 faixas, porque uma amostra aleatória teria 80% de
  casos óbvios. As métricas são reponderadas para a população;
- o Gemini rotula uma ficha de cada par (cadastro + pessoas em comum, com papel e
  em quantas empresas cada uma aparece). São 10 pares por chamada, com saída
  estruturada e retomada automática depois de erro 429/503;
- 60 pares separados para revisão humana às cegas, para medir quanto confiar no
  LLM (kappa).

28% saíram "incerto". Olhei os casos: quase sempre é um administrador profissional
em comum e mais nada. Isso é ambiguidade real da tarefa. Rodei a análise dos dois
jeitos (descartando e contando como "não") e as conclusões não mudam.

**Desafio 2: aprender os pesos em vez de chutar.** Os pesos 1,0 / 0,6 / 0,05 eram
a parte mais arbitrária do projeto. Treinei um gradient boosting com 22 features
(papéis, grau, endereço, CNAE, similaridade de nome, capital) usando os rótulos
do LLM. É uma destilação: o LLM leva ~10 s por chamada, o modelo pontua 2,9
milhões de pares em segundos.

**Desafio 3: o agente.** Function calling com quatro ferramentas sobre o SQLite
da versão web. O que deu trabalho não foi fazer funcionar, foi confiar na resposta:

- o modelo às vezes cortava o fim do CNPJ ("6038310" em vez de 60383106). A
  avaliação pegou isso e eu coloquei uma correção pós-geração com teste;
- a cota gratuita (15 req/min) virou restrição de produto: retry lendo o
  `retryDelay` do erro, no máximo 2 perguntas em paralelo e limite por hora.

**Engenharia.** Pipeline reprodutível (semente fixa no Louvain: antes cada
execução dava um número diferente de grupos), caminhos centralizados, 9 testes
unitários sem dados nem API. A versão web roda o dataset inteiro com 84 MB de RAM
(era 2,8 GB) trocando CSV em memória por SQLite.

## 4. Métricas e resultados (6 min)

**Na ligação, o modelo ganha, e o ganho é real.** ROC-AUC de 0,742 (regra manual)
para 0,804, com IC 95% de +0,025 a +0,098 por bootstrap. Tudo com validação
cruzada agrupada, então nenhum par avaliado foi visto no treino.

**Nos grupos, não ganha.** Esse é o slide que eu mais gosto (gráfico
`viz/avaliacao_fig/curva_operacao.png`):

| | Precisão | Recall | F1 |
|---|---|---|---|
| Regra, corte 0,10 (o que estava em produção) | 74,5% | 97,3% | 84,4% |
| Regra, corte 0,30 | 79,1% | 91,9% | 85,0% |
| Modelo + Louvain | 77,1% | 93,8% | 84,6% |

Por quê: o Louvain junta empresas por caminhos indiretos. 74% dos pares que a
regra corta acabam no mesmo grupo mesmo assim. Melhorar a ligação individual não
resolve um problema de transitividade. Testei três formas de passar o modelo para
o Louvain e as três ficaram na mesma curva, o que descartou a minha hipótese de
que o problema era a escala do peso.

O que a avaliação me deu de concreto: o corte em produção estava frouxo, e agora
sei o preço de cada ponto de operação. Para risco de crédito eu prefiro recall
(deixar uma empresa ligada de fora subestima a exposição). Para prospecção, a
precisão importa mais.

E sei o limite da própria medida: com 1.266 pares decididos, só detecto diferença
de F1 a partir de uns 2 pontos.

**Agente:** 10 perguntas com resposta conhecida, 3 rodadas cada. 97% das rodadas
aprovadas, 100% com a ferramenta certa, zero CNPJ inventado. A única falha foi o
CNPJ truncado que levou à correção. Mediana de 16 s e ~3.400 tokens por pergunta.

## 5. Aprendizados e próximos passos (3 min)

- Medir antes de sofisticar. A ideia de "clusterizar com ML" parecia o upgrade
  óbvio; a avaliação mostrou que o ganho estava em outro lugar.
- O avaliador também erra. Corrigi o meu duas vezes: ele reprovava respostas
  certas (exigia um único caminho de ferramentas, não reconhecia CNPJ com pontos)
  e contava o número do grupo como alucinação.
- LLM como anotador é barato e rápido, mas só vale com concordância humana medida.

Próximos passos, em ordem:

1. terminar a revisão humana e medir o kappa humano × LLM;
2. atacar a transitividade: clusterização com restrição (pares "não" do modelo
   como cannot-link) ou Leiden com CPM, que controla melhor o tamanho dos grupos;
3. mais rótulos nos estratos difíceis, que é onde as diferenças aparecem;
4. levar a probabilidade do modelo para a interface, mostrando por que duas
   empresas foram ligadas.

## Perguntas que provavelmente vêm

**"Por que confiar no rótulo do LLM?"** Não confio às cegas: separei 60 pares para
revisão humana às cegas e o script de concordância (kappa) está pronto. Também
rodei a análise com dois tratamentos de "incerto" para ver se a conclusão era
frágil.

**"Por que gradient boosting e não uma GNN?"** 1.266 rótulos. Uma GNN precisaria
de muito mais dado, e o modelo tabular já mostrou que o gargalo nem é a ligação.

**"Quanto custa?"** Rotular 1.750 pares deu 175 chamadas, uns 12 minutos na cota
gratuita. O agente gasta ~3.400 tokens por pergunta.

**"Os dados são sensíveis?"** São públicos (Receita), com CPF já mascarado na
origem. A versão web não guarda telefone, e-mail nem nome de sócio, e o script de
deploy falha se encontrar essas colunas.

**"O que você faria diferente?"** Montaria a avaliação no começo, não no fim. Passei
um bom tempo calibrando pesos no olho antes de ter como medir.
