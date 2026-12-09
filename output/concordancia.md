# Concordância humano × LLM

60 pares revisados às cegas.

- Concordância: **53%**
- Kappa de Cohen: **0.20** (>0,6 substancial · >0,8 quase perfeita)
- Concordância quando os dois decidiram (sem 'incerto'): 91% em 33 pares

## Matriz de confusão

```
                LLM sim  LLM nao  LLM incerto
humano sim           27        3           15
humano nao            0        3            5
humano incerto        1        4            2
```

## Discordâncias

### 43311289-44341348 (cortado_fraco) — humano: sim, LLM: incerto
LLM: A única ligação é um administrador que atua em várias empresas, sendo comum em estruturas de SCP.
Comentário: SCPs da mesma ICR, mesmo endereço

### 24875215-51195872 (entre_grupos) — humano: sim, LLM: incerto
LLM: A pessoa em comum ocupa cargo de administracao sem vinculo evidente de controle societario direto.
Comentário: conselheiro de holding familiar e sócio da clínica, aparece em só 4 (confiança baixa)

### 2864089-11467232 (aresta_fraca) — humano: sim, LLM: nao
LLM: A única pessoa em comum é um sócio administrador que aparece em dezenas de empresas, sem indícios de controle comum ou vínculo familiar.
Comentário: sócio-adm das duas lojas de calçados numeradas, 19 empresas parece rede própria

### 27133539-56089515 (entre_grupos) — humano: nao, LLM: incerto
LLM: Embora haja uma pessoa em comum na alta gestão, uma é uma sociedade anônima patrimonial e a outra é uma associação empresarial.
Comentário: a B é associação patronal, não é controlada

### 5533853-83032060 (aresta_media) — humano: sim, LLM: incerto
LLM: Embora compartilhem o mesmo administrador e estejam na mesma cidade, atuam em segmentos de tecnologia distintos e não há dados suficientes de controle societário.
Comentário: mesmo sócio-adm, aparece em 4, mesma cidade

### 43666942-63232941 (aresta_fraca) — humano: sim, LLM: incerto
LLM: Compartilham um sócio administrador, mas operam em setores e localidades totalmente diferentes, o que pode ser apenas uma atuação profissional recorrente.
Comentário: sócio na A, sócio-adm da holding B (PRMS), aparece em 5

### 552984-31759521 (aresta_media) — humano: sim, LLM: nao
LLM: Apesar de compartilharem o mesmo socio, as empresas atuam em ramos completamente diferentes e sem relacao operacional ou geografica.
Comentário: sobrenome Cesário Araújo bate com a razão social da A

### 30319659-57457832 (aresta_media) — humano: sim, LLM: incerto
LLM: Compartilham uma unica socia administradora, mas estao localizadas em cidades diferentes e possuem objeto social generico de servicos.
Comentário: sócia-adm das duas, aparece em 2, mesmo ramo

### 22912725-30993105 (cortado_fraco) — humano: nao, LLM: incerto
LLM: O único vínculo é um administrador profissional presente em um grande número de empresas.
Comentário: administrador em 25, nomes e estados sem relação

### 44140365-44568747 (entre_grupos) — humano: sim, LLM: incerto
LLM: Compartilham apenas um sócio minoritário, sem evidências suficientes de que formem um grupo econômico integrado.
Comentário: sócio das duas, aparece em 4, mesmo ramo (pode ser só sócio médico)

### 6989733-11972760 (cortado_hub) — humano: sim, LLM: nao
LLM: O compartilhamento restringe-se a um administrador profissional que atua em dezenas de outras sociedades.
Comentário: SPEs no mesmo endereço (sede da Gafisa), mesmo administrador

### 47699307-54282062 (aresta_media) — humano: incerto, LLM: sim
LLM: Ambas atuam na área de oftalmologia na mesma cidade (Itajaí/SC) e compartilham a mesma sócia-administradora.
Comentário: médica sócia do hospital e dona da CRD, provável minoritária na A

### 27079857-40142629 (entre_grupos) — humano: sim, LLM: incerto
LLM: A única ligação é uma pessoa em comum que aparece em diversas empresas, sendo insuficiente para caracterizar grupo econômico.
Comentário: sócio das duas, aparece em 9, região vizinha

### 9433696-62670370 (aresta_media) — humano: sim, LLM: incerto
LLM: Ha um socio administrador em comum entre as duas empresas, porem os ramos de atividade e as localidades sao completamente distintos.
Comentário: sócio-adm das duas, aparece em 2, nome bate com a A

### 15449623-52451574 (cortado_hub) — humano: sim, LLM: incerto
LLM: O administrador em comum aparece em dezenas de empresas, indicando um gestor profissional e não um vínculo definitivo de grupo.
Comentário: mesmo endereço e sala, padrão de numeração de incorporadora

### 7243451-49053130 (aresta_fraca) — humano: incerto, LLM: nao
LLM: Tratam-se de consórcios de empresas diferentes que compartilham um administrador profissional.
Comentário: dois consórcios com a Sysfer, consórcio não tem controle único

### 803950-17242027 (aresta_fraca) — humano: incerto, LLM: nao
LLM: Apenas um administrador em comum entre comércio hospitalar e transporte sem outros indícios de ligação.
Comentário: só administrador na B, ramos e cidades sem relação

### 6803952-10876089 (aresta_fraca) — humano: nao, LLM: incerto
LLM: Envolve um comite financeiro de campanha eleitoral antiga e uma loterica local, com ligacao apenas por uma pessoa, sem elementos suficientes para definir grupo.
Comentário: comitê eleitoral não forma grupo

### 50807636-53983370 (cortado_hub) — humano: sim, LLM: incerto
LLM: São SPEs de geração distribuída que compartilham um administrador profissional, o qual atende a dezenas de outras empresas, indicando gestão terceirizada.
Comentário: SPEs de geração distribuída com o mesmo padrão de nome, sócio-adm na B

### 62546111-62742131 (aresta_fraca) — humano: nao, LLM: incerto
LLM: A única ligação é um diretor em comum que aparece em várias outras empresas, o que constitui um sinal fraco.
Comentário: só diretor em comum, nomes e endereços sem relação

### 37348769-57461150 (entre_grupos) — humano: incerto, LLM: nao
LLM: Possuem apenas um sócio em comum em locais diferentes do setor médico, sem evidência de dependência ou controle cruzado.
Comentário: médica sócia das duas, cara de pejotização de plantão

### 22845311-41358200 (entre_grupos) — humano: sim, LLM: incerto
LLM: Compartilham apenas um administrador, o que pode ser um prestador de serviços ou executivo contratado.
Comentário: administrador das duas, aparece em só 4

### 13402325-55168339 (aresta_media) — humano: sim, LLM: incerto
LLM: Apesar de compartilharem um sócio com sobrenome Neves, os ramos de atuação são completamente distintos (vestuário e cirurgia pediátrica).
Comentário: Neves Junior é sócio das duas, nome bate com a A

### 61544538-62427942 (cortado_hub) — humano: sim, LLM: incerto
LLM: As pessoas em comum são administradores profissionais que aparecem em dezenas de outras empresas, o que é um sinal fraco.
Comentário: SPEs BRZ, mesmo padrão de nome

### 53460674-61480488 (entre_grupos) — humano: sim, LLM: incerto
LLM: Os executivos em comum atuam como administradores em múltiplos negócios corporativos e fundos, sinal fraco de grupo.
Comentário: duas pessoas em comum, holding + S.A. investida

### 20674619-45413452 (cortado_fraco) — humano: incerto, LLM: nao
LLM: O único elo é um administrador profissional que figura em diversas empresas do mercado.
Comentário: dois postos no RJ, administrador em 17

### 34488637-46688889 (cortado_hub) — humano: nao, LLM: incerto
LLM: O administrador em comum atua em dezenas de empresas distintas, sugerindo prestação de serviços de gestão e não vínculo societário.
Comentário: administrador em 77, ramos sem relação

### 32205900-37196202 (cortado_hub) — humano: sim, LLM: incerto
LLM: Os mesmos administradores profissionais aparecem em dezenas de empresas do mesmo endereço, indicando atuação em estruturas padronizadas mas sem evidência conclusiva de grupo econômico próprio.
Comentário: SMR no mesmo endereço, mesmo padrão de nome

