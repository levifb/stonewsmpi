# -*- coding: utf-8 -*-
"""
Monta a pasta que vai pro Hugging Face Space, em web/_space/.

  python web/preparar_space.py

O Space e um repositorio git separado (do HF, nao do GitHub). Este script junta
exatamente os arquivos que ele precisa — nada do pipeline, nada de dado pessoal,
nada de chave — e confere que a chave do Gemini nao vazou junto.
"""

import os
import json
import shutil
import sqlite3
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DEST = os.path.join(AQUI, "_space")

# (origem, destino) — README_SPACE.md vira README.md porque o HF le o frontmatter de la
ARQUIVOS = [
    (os.path.join(AQUI, "app_web.py"),        "app_web.py"),
    (os.path.join(AQUI, "Dockerfile"),        "Dockerfile"),
    (os.path.join(AQUI, "requirements-web.txt"), "requirements-web.txt"),
    (os.path.join(AQUI, "exemplos.json"),     "exemplos.json"),
    (os.path.join(AQUI, "grupos_llm.json"),   "grupos_llm.json"),
    (os.path.join(AQUI, "README_SPACE.md"),   "README.md"),
    (os.path.join(RAIZ, "src", "rotulador_llm.py"),  "rotulador_llm.py"),
    (os.path.join(RAIZ, "src", "caminhos.py"),       "caminhos.py"),
    (os.path.join(AQUI, "grupos.db"),         "grupos.db"),
]
PASTAS = [(os.path.join(AQUI, "vendor"), "vendor")]


def conferir_banco(db):
    """O banco publico NAO pode ter telefone/e-mail. Falha ruidosamente se tiver."""
    cx = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    cols = set()
    for (tabela,) in cx.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        for c in cx.execute(f"PRAGMA table_info({tabela})"):
            cols.add(c[1].lower())
    proibidas = cols & {"telefone", "email", "e_mail", "tel"}
    if proibidas:
        sys.exit(f"ABORTADO: o banco tem coluna de contato pessoal: {proibidas}")
    n = cx.execute("SELECT COUNT(*) FROM empresa").fetchone()[0]
    g = cx.execute("SELECT COUNT(*) FROM cluster").fetchone()[0]
    cx.close()
    return n, g


def main():
    faltando = [o for o, _ in ARQUIVOS if not os.path.exists(o)]
    if faltando:
        sys.exit("ERRO: faltam arquivos:\n  " + "\n  ".join(faltando) +
                 "\n\nRode `python web/build_db.py` se for o grupos.db.")

    n, g = conferir_banco(os.path.join(AQUI, "grupos.db"))

    if os.path.exists(DEST):
        shutil.rmtree(DEST)
    os.makedirs(DEST)

    for origem, nome in ARQUIVOS:
        shutil.copy2(origem, os.path.join(DEST, nome))
        mb = os.path.getsize(origem) / 1e6
        print(f"  + {nome:<24} {mb:8.1f} MB")
    for origem, nome in PASTAS:
        shutil.copytree(origem, os.path.join(DEST, nome))
        print(f"  + {nome + '/':<24}")

    # lixo de execucao local nao vai pro Space
    for raiz, pastas, _ in os.walk(DEST):
        for p in list(pastas):
            if p == "__pycache__":
                shutil.rmtree(os.path.join(raiz, p), ignore_errors=True)
                pastas.remove(p)

    # rede de seguranca: nenhuma chave pode ir junto
    for raiz, _, arquivos in os.walk(DEST):
        for a in arquivos:
            if "gemini" in a.lower() or a.endswith(".key") or a.startswith(".env"):
                sys.exit(f"ABORTADO: {a} parece uma chave — nao pode ir pro Space.")

    with open(os.path.join(DEST, ".gitattributes"), "w", encoding="utf-8") as f:
        f.write("grupos.db filter=lfs diff=lfs merge=lfs -text\n")

    total = sum(os.path.getsize(os.path.join(r, a))
                for r, _, arq in os.walk(DEST) for a in arq) / 1e6
    n_ex = len(json.load(open(os.path.join(DEST, "exemplos.json"), encoding="utf-8")))

    print(f"\nPRONTO: {DEST}")
    print(f"  {n:,} empresas · {g:,} grupos · {n_ex} exemplos na vitrine")
    print(f"  {total:,.0f} MB no total (o Hub guarda o grupos.db como LFS)")
    print("\nProximo passo: veja as instrucoes em web/DEPLOY.md")


if __name__ == "__main__":
    main()
