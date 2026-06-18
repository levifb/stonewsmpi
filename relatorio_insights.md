# Relatório de Insights Analíticos
### Detecção de padrões na rede societária — grupos econômicos

Análise sobre a amostra Socios0 da Receita Federal: **2.051.201 empresas** em **630.854 grupos**. Cobre os três itens de *Insights Analíticos* do edital: hubs de risco, concentração setorial e tipologias de fachada.

![dist](insights_fig/dist_tamanho.png)

## 1. Hubs de risco

Hubs são nós que conectam muitas empresas — frequentemente o ponto de risco (laranjas, sócios profissionais, escritórios-serviço) ou de controle (holdings).

**Pessoas-hub.** 312 pessoas são sócias de **50+ empresas**; a maior está em **1.464 empresas**. Quando uma pessoa é sócia de empresas espalhadas por muitos grupos distintos, é forte indício de sócio profissional / laranja (a base de uma rede tipo *estrela* — ver Tipologia T3).

| Pessoa | Nº empresas | Nº grupos distintos |
| --- | --- | --- |
| ANDERSON COSTA REIS | 1.464 | 1 |
| RICARDO ELIAS RESTUM ANTONIO FILHO | 1.220 | 4 |
| KATIA MARIA BEZERRA SILVA | 892 | 3 |
| LUIZ FELIPPE FRANCIS DE LIMA CAMIL | 716 | 2 |
| LEONARDO DE LEMOS LEMER | 505 | 3 |
| MARCUS AUGUSTE PIMENTA | 475 | 8 |
| FERNANDO ANTONIO KULNIG CINELLI | 463 | 26 |
| DAVID JHONATAS DOS SANTOS PINTO | 441 | 7 |
| FERNANDO AURELIO DE AZEVEDO NETTO | 375 | 3 |
| CARLOS EDUARDO DAFLON DE ALBUQUERQ | 329 | 3 |
| ARNALDO RONALDO CORREA GLAVAM JUNI | 325 | 4 |
| THIAGO FERREIRA SAMARY | 300 | 2 |
| MIGUEL MAIA MICKELBERG | 293 | 21 |
| CINTHIA GAMA PEREIRA | 288 | 1 |
| CELSO ANTONIO ALVES | 283 | 20 |
| LARISSA PAULA MACHADO LINS DE MEDE | 283 | 1 |
| SURYA GUEDES MENDONCA | 279 | 5 |
| LAURA RIBEIRO HENRIQUES | 276 | 11 |
| RAMON MARQUES DE AGUIAR | 272 | 7 |
| MARCELO QUEIROZ CAMILO | 269 | 6 |

**Endereços-hub.** Poucos endereços concentram milhares de empresas — escritórios de contabilidade / endereços virtuais. 4.574 endereços têm mais de 20 empresas; o maior reúne **2.410**. Esses são excluídos da validação por sede comum (senão colariam empresas sem relação).

| Endereço | Nº empresas | Nº grupos distintos |
| --- | --- | --- |
| AVENIDA PAULISTA, 1636 CONJ  1504 - BELA VISTA,  | 2.410 | 1.848 |
| AVENIDA PAULISTA, 1471 SALA  1110 - BELA VISTA,  | 1.784 | 1.456 |
| RUA PAIS LEME, 215 CONJ  1208 E 1209 - PINHEIROS | 1.351 | 1.176 |
| ALAMEDA RIO NEGRO, 503 SALA  2020 - ALPHAVILLE C | 1.337 | 1.063 |
| AVENIDA PAULISTA, 1106 SALA  01                  | 1.301 | 1.236 |
| AVENIDA BRIGADEIRO FARIA LIMA, 1811 CONJUNTOS 13 | 1.024 | 831 |
| AVENIDA REPUBLICA DO LIBANO, 251       SALA 2406 | 1.018 | 577 |
| RUA CEL JOSE EUSEBIO, 95 CASA  13 - HIGIENOPOLIS | 956 | 742 |
| RUA RIO GRANDE DO NORTE, 1435 PAVMTO7O. SALA     | 748 | 608 |
| AVENIDA PAULISTA, 171 ANDAR 4 - BELA VISTA, SAO  | 585 | 338 |
| AVENIDA ENG LUIZ CARLOS BERRINI, 1748 CONJ  1710 | 521 | 418 |
| ALAMEDA RIO NEGRO, 1030 COND  STADIUM ESCRIT 206 | 513 | 377 |
| RUA VISCONDE DE SEPETIBA, 935 SALA  518 - CENTRO | 498 | 57 |
| RUA WALTER DA SILVA CASE, 136       A - MAURICIO | 485 | 1 |
| AVENIDA PORTUGAL, 1148 QUADRAL29                 | 483 | 332 |
| RUA JOSE VERSOLATO, 111 BLOCO B                  | 474 | 370 |
| AVENIDA PREF OSMAR CUNHA, 416 SALA  1108 - CENTR | 472 | 399 |
| RUA BOM JESUS, 212 SALA  1003                AND | 468 | 364 |
| AVENIDA BRIG FARIA LIMA, 2369 ANDAR 11           | 451 | 370 |
| AVENIDA DAS NACOES UNIDAS, 14401 ANDAR 14  SL 14 | 450 | 203 |

**Empresas controladoras.** As empresas com maior grau ponderado são o núcleo de controle dos grupos — tipicamente holdings.

| Empresa (controladora central) | Grau ponderado | Tam. do grupo |
| --- | --- | --- |
| MEDICALMAIS SERVICOS EM SAUDE LTDA | 1286.0 | 644 |
| LIDER SERVICOS MEDICOS LTDA | 912.0 | 457 |
| KSB SOLUCOES EM SAUDE | 876.0 | 439 |
| AVDV ESTETICA LTDA | 856.0 | 429 |
| 4ID SERVICOS MEDICOS LTDA | 850.0 | 831 |
| EBES SISTEMAS DE ENERGIA SA | 824.8 | 676 |
| 4ID MEDICOS ASSOCIADOS | 812.0 | 831 |
| KROS SAUDE SAO PAULO CLINICA MEDICA E CI | 798.1 | 16.115 |
| RM SCAN SERVICOS MEDICOS LTDA | 776.0 | 389 |
| AURIS GESTAO EM SAUDE | 746.0 | 374 |
| AG CAPITAL TAXTECH LTDA | 718.0 | 439 |
| MEDSENIOR SERVICOS EM SAUDE LTDA | 686.0 | 344 |
| MRV ENGENHARIA E PARTICIPACOES SA | 654.1 | 903 |
| DAFLON ATENDIMENTOS MEDICOS  LTDA. | 654.0 | 328 |
| SOLIDA SAUDE SERVICOS MEDICOS LTDA | 636.7 | 16.115 |
| VORR CARE ASSISTENCIA INTEGRAL LTDA | 630.0 | 316 |
| BOAS NOVAS GESTAO DE SAUDE LTDA | 611.5 | 16.115 |
| FORSAUDE SERVICOS MEDICOS LTDA | 576.0 | 289 |
| MEDNORTH SERVICOS EM SAUDE LTDA | 566.0 | 284 |
| LAPARO SERVICOS MEDICOS E ASSESSORIA LTD | 565.4 | 16.115 |


![pessoas](insights_fig/pessoas.png)

![enderecos](insights_fig/enderecos.png)

## 2. Setores com alta concentração de conglomerados

Para cada setor (CNAE) medimos (a) a fração de empresas em **grupos grandes** (≥ 50 empresas) e (b) o **HHI** (soma dos quadrados das fatias de cada grupo no setor; perto de 1 = um único grupo domina).

Os setores mais dominados por conglomerados são **intensivos em capital / regulados** — petróleo e gás, hospitalar, energia, construção pesada — onde as altas barreiras de entrada concentram o mercado em poucos grupos:

| Setor (CNAE) | Empresas | Nº grupos | % em grupos grandes |
| --- | --- | --- | --- |
| Extração de petróleo e gás natural | 320 | 87 | 81.2% |
| Atividades de atendimento em pronto-socorro e  | 9.793 | 2.710 | 68.5% |
| Atividades de atendimento hospitalar, exceto p | 7.847 | 2.356 | 67.7% |
| Construção de redes de abastecimento de água,  | 1.189 | 419 | 65.9% |
| Construção de rodovias e ferrovias | 2.249 | 824 | 64.6% |
| Geração de energia elétrica | 4.418 | 1.156 | 64.3% |
| Serviços de ressonância magnética | 248 | 124 | 63.7% |
| Comércio atacadista de energia elétrica | 413 | 230 | 62.7% |
| Serviços de tomografia | 577 | 228 | 62.6% |
| Atividades de coordenação e controle da operaç | 671 | 267 | 62.0% |
| Atividades de atenção ambulatorial não especif | 6.559 | 2.603 | 56.8% |
| Construção de obras de arte especiais | 319 | 173 | 56.7% |
| Atividade médica ambulatorial com recursos par | 9.431 | 3.794 | 54.6% |
| Montagem e instalação de sistemas e equipament | 355 | 200 | 52.1% |
| Serviços de diálise e nefrologia | 343 | 150 | 51.6% |

Pelo HHI (concentração num **único** grupo), o destaque é a **extração de petróleo e gás**, praticamente controlada por um só grupo:

| Setor (CNAE) | Empresas | HHI | % em grupos grandes |
| --- | --- | --- | --- |
| Extração de petróleo e gás natural | 320 | 0.244 | 81.2% |
| Serviços de telefonia fixa comutada - STFC | 401 | 0.088 | 45.4% |
| Montagem e instalação de sistemas e equipament | 355 | 0.073 | 52.1% |
| Serviços de tomografia | 577 | 0.072 | 62.6% |
| UTI móvel | 205 | 0.066 | 50.7% |
| Atividades de atenção ambulatorial não especif | 6.559 | 0.053 | 56.8% |
| Edição integrada à impressão de livros | 436 | 0.048 | 31.4% |
| Construção de redes de abastecimento de água,  | 1.189 | 0.035 | 65.9% |
| Serviços de ressonância magnética | 248 | 0.035 | 63.7% |
| Atividades de atendimento em pronto-socorro e  | 9.793 | 0.034 | 68.5% |
| Serviços de diálise e nefrologia | 343 | 0.031 | 51.6% |
| Atividades de consultoria e auditoria contábil | 2.188 | 0.030 | 34.5% |


![setores](insights_fig/setores.png)

## 3. Tipologias de redes de fachada / ocultação patrimonial

Detectores aplicados aos 48.724 grupos com ≥ 5 empresas. Cada um sinaliza um padrão suspeito (não é prova — é priorização para investigação).

**T1 — Sede comum + capital simbólico** (248 grupos). ≥5 empresas do grupo no MESMO endereço real (excluídos escritórios-serviço) e capital mediano abaixo de R$ 10.000,00. Operação concentrada numa sede com capital irrisório.

| Grupo | Empresas | Na mesma sede | Endereço |
| --- | --- | --- | --- |
| 101027 | 5 | 5 | RUA CONSELHEIRO JOAQUIM CAETANO, 1160 SA |
| 101164 | 11 | 10 | RUA PDE LUCIANO, 97 - JARDIM FRANCA, SAO |
| 101250 | 6 | 6 | RUA KIRI, 153 - PARQUE RESIDENCIAL QUEBE |
| 101371 | 5 | 5 | RUA PIONEIRO JOSÉ AUGUSTO GASPAR, 319 -  |
| 101391 | 6 | 5 | RUA VÍTOR DO AMARAL, 816 - JARDIM ALVORA |
| 101422 | 18 | 10 | AVENIDA REBOUCAS, 3482 - PINHEIROS, SAO  |

**T2 — Holding-pesada / só participações** (699 grupos). ≥60% das empresas do grupo são holdings/participações — estrutura típica de blindagem/ocultação patrimonial, pouca atividade operacional.

| Grupo | Empresas | % holding | Exemplo |
| --- | --- | --- | --- |
| 100127 | 5 | 60% | SOLUCOES 365 S.A. |
| 100271 | 7 | 100% | OPALUS A001.22 PARTICIPACOES S.A. |
| 101164 | 11 | 100% | RODMAN EMPREENDIMENTOS E PARTICIPA |
| 103 | 5 | 80% | SQUADRA UNIVERSALE DUO PARTICIPACO |
| 103139 | 56 | 96% | MEDSTAFF SEVICOS MEDICOS LTDA - SC |
| 103150 | 5 | 60% | FMST CONSULTORIA EMPRESARIAL LTDA  |

**T3 — Estrela de laranja.** Grupos centrados numa única pessoa sócia de muitas empresas (ver Hubs de risco, Módulo 1): as pessoas no topo daquela tabela são o centro de redes-estrela.

**T4 — Fragmentação / structuring** (807 grupos). ≥5 empresas do grupo no MESMO CNAE com capital baixo — fatiamento de uma operação entre vários CNPJs.

| Grupo | Empresas | Mesmo CNAE | Atividade |
| --- | --- | --- | --- |
| 100271 | 7 | 7 | Holdings de instituições não-finance |
| 100665 | 10 | 6 | Geração de energia elétrica |
| 10073 | 28 | 14 | Incorporação de empreendimentos imob |
| 100919 | 5 | 5 | Corretagem na compra e venda e avali |
| 101027 | 5 | 5 | Treinamento em desenvolvimento profi |
| 101164 | 11 | 8 | Holdings de instituições não-finance |


