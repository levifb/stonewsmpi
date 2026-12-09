"""
Caminhos do projeto, resolvidos a partir da raiz do repositorio (e nao do
diretorio de onde o script foi chamado). Assim `python src/clusters.py` funciona
de qualquer lugar.

  dados_brutos/  arquivos da Receita Federal (baixados por dadosstone.py)
  output/        tudo que o pipeline gera
  viz/           HTML e figuras
"""

import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados_brutos")
OUT = os.path.join(RAIZ, "output")
VIZ = os.path.join(RAIZ, "viz")


def dados(nome):
    return os.path.join(DADOS, nome)


def out(nome):
    return os.path.join(OUT, nome)


def viz(nome):
    return os.path.join(VIZ, nome)
