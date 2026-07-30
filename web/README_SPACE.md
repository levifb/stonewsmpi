---
title: Grupos Econômicos do CNPJ
emoji: 🕸️
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Detecção de grupos econômicos na rede societária do CNPJ
---

# Quem é dono de quem?

Empresas do mesmo dono raramente se declaram como grupo — mas se traem pela rede de
sócios. Este projeto reconstrói essa rede a partir dos **Dados Públicos do CNPJ**
(Receita Federal) e detecta **grupos econômicos** automaticamente.

**2.051.201 empresas · 630.854 grupos detectados.** Busque qualquer CNPJ.

## A ideia

O peso de uma ligação não mede a importância da pessoa, e sim **a probabilidade de
duas empresas pertencerem ao mesmo grupo**. Um sócio-fundador compartilhado vale
muito; um procurador ou contador compartilhado, quase nada.

```
peso(A, B) =  Σ    w_papel(p,A) · w_papel(p,B) · especificidade(p)
           p em comum

especificidade(p) = 1 / log2(1 + grau(p))     # IDF: penaliza hubs
```

Dois controles de ruído: **cap de hub** (pessoas com mais de 25 empresas não geram
pares) e **corte de arestas fracas** (peso < 0,10) antes do Louvain.

## Pipeline

| Etapa | Saída |
|-------|-------|
| Grafo bipartido pessoa↔empresa, com peso por papel | `arestas.csv` |
| Projeção empresa↔empresa (IDF + cap de hub) | `grafo_empresas.csv` |
| Corte de arestas fracas + Louvain | `clusters_empresas.csv` |
| Enriquecimento (razão social, CNAE, endereço) | `empresas_info.csv` |

## O que dá pra ver aqui

- **Nomes diferentes, mesmo dono** — grupos que nenhuma busca textual acharia.
- **Validação por endereço** — 📍 marca empresas do grupo que dividem a mesma sede,
  ignorando endereços de contador/virtual (mais de 20 empresas no país).
- **Refino local** — grupos grandes são aglomerados que o Louvain fundiu. O slider
  roda um segundo Louvain só dentro do grupo, separando os sub-grupos reais.
- **Rotulagem semântica** — marca e setor real do grupo, além do CNAE estático.

## Limitações (honestas)

- Grupos muito grandes (300+) costumam ser **blobs**: PJs ligadas por contadores em
  comum, não por propriedade. O refino existe justamente por isso, e o painel avisa.
- A Receita não publica participação societária (%), então o peso é por **papel**,
  não por controle efetivo.
- O grafo cobre vínculos societários. Controle via fundo, procuração ou laranja não
  aparece.

## Sobre esta versão

Roda em SQLite (~440 MB, indexado) em vez de carregar os CSV na memória: ~85 MB de
RAM e startup imediato, contra 2,8 GB e ~3 min da versão local. O dataset é o mesmo
e completo — nada foi amostrado.

**Telefones e e-mails foram removidos desta versão pública.** Eles existem na fonte
da Receita e são usados na versão local para validar grupos por contato
compartilhado, mas republicá-los num buscador aberto é outra coisa.

Rotulagem: os grupos da vitrine têm rótulo gerado por LLM (cache); buscas livres
usam uma heurística local. A versão pública não faz chamadas de API.

Fonte: [Dados Públicos CNPJ](https://dadosabertos.rfb.gov.br/CNPJ/) — Receita Federal.
