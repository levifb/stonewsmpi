"""
Peso de PAPEL (w_papel) por codigo de QUALIFICACAO do socio (tabela da RFB).

A escala NAO e' linear 1..5. Ela aproxima "log-odds de controle comum": quanto
o tipo de vinculo indica que a pessoa amarra a empresa a um grupo economico.

  1.00  Propriedade real    (socio, titular, fundador, beneficiario final...)
  0.60  Direcao/controle    (presidente, diretor, administrador, conselheiro)
  0.40  Socio fraco/gestao  (comanditario, s/ capital, de industria, tesoureiro)
  0.20  Nomeacao legal      (liquidante, interventor, inventariante, adm. judicial)
  0.05  Ruido               (procurador, tabeliao, pai/mae, consul, sindico...)

Esses numeros sao um ponto de partida calibravel. Ajuste os conjuntos abaixo se
seus clusters conhecidos nao baterem.
"""

# code -> peso. Montado a partir de faixas para facilitar a edicao.
_FAIXAS = {
    1.00: {"22", "23", "24", "31", "34", "37", "38", "47", "48", "49", "50",
           "52", "54", "55", "65", "66", "67", "68", "69", "74", "75", "78", "79"},
    0.60: {"05", "08", "10", "16", "28", "70", "71", "72", "73"},
    0.40: {"25", "26", "29", "30", "33", "53", "56", "57", "58"},
    0.20: {"11", "12", "13", "18", "64"},
    0.05: {"00", "09", "14", "15", "17", "19", "20", "21", "32", "35", "39",
           "40", "41", "42", "43", "46", "51", "59", "60", "61", "62", "63"},
}

# Qualificacoes desconhecidas: tratadas como ruido leve.
W_PADRAO = 0.05

W_PAPEL = {cod: w for w, cods in _FAIXAS.items() for cod in cods}


def w_papel(qualificacao):
    """Peso do tipo de vinculo. Codigos desconhecidos -> W_PADRAO."""
    return W_PAPEL.get((qualificacao or "").strip(), W_PADRAO)
