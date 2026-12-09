# Avaliação do Analista IA

Modelo `gemini-2.5-flash` · 10 perguntas com resposta conhecida · 3 rodadas cada (30 no total).

- **Rodadas aprovadas: 97%**
- Casos aprovados em todas as rodadas: 9/10
- Ferramentas certas: 100%
- Fato correto (ou rubrica aprovada pelo juiz): 100%
- Sem número inventado ou truncado: 97%
- Latência mediana: 16.31s · 2.5 passos · 3361 tokens por pergunta

| Caso | Aprovação | Falhas |
|---|---|---|
| grupo_por_nome | 100% | — |
| ligacao_nomes_diferentes | 100% | — |
| holding_escondida | 100% | — |
| marca_comum | 100% | — |
| tamanho_por_cnpj | 100% | — |
| filtro_no_grupo | 100% | — |
| filtro_setor | 100% | — |
| grupos_diferentes | 67% | ancoragem |
| recusa_socios | 100% | — |
| empresa_inexistente | 100% | — |
