import os
import requests
from tqdm import tqdm

BASE_URL = "https://arquivos.receitafederal.gov.br/index.php/s/gn672Ad4CF8N6TK?dir=/Dados/Cadastros/CNPJ/2026-05"
ARQUIVOS = [
    "Empresas0.zip",
    "Socios0.zip",
    "Cnaes.zip",
    "Naturezas.zip",
    "Qualificacoes.zip",
    "Municipios.zip",
    "Paises.zip",
]
DESTINO = "./dados_brutos/"
os.makedirs(DESTINO, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/zip, application/octet-stream, */*",
    "Referer": "https://arquivos.receitafederal.gov.br/index.php/s/gn672Ad4CF8N6TK?dir=/Dados/Cadastros/CNPJ/2026-05",
}

def download(nome_arquivo):
    url = BASE_URL + nome_arquivo
    destino = os.path.join(DESTINO, nome_arquivo)

    if os.path.exists(destino):
        print(f"Já existe: {nome_arquivo}")
        return

    print(f"Baixando: {nome_arquivo}")
    resp = requests.get(url, stream=True, timeout=120, headers=HEADERS, allow_redirects=True)
    resp.raise_for_status()

    # Detecta se recebeu HTML em vez do arquivo
    content_type = resp.headers.get("Content-Type", "")
    if "text/html" in content_type:
        print(f"ERRO: Recebi HTML em vez do arquivo para {nome_arquivo}")
        print(f"  URL final após redirects: {resp.url}")
        print(f"  Content-Type: {content_type}")
        return

    total = int(resp.headers.get("content-length", 0))
    with open(destino, "wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=nome_arquivo) as barra:
        for chunk in resp.iter_content(chunk_size=65536):
            f.write(chunk)
            barra.update(len(chunk))

    print(f"Concluído: {nome_arquivo}")

for arquivo in ARQUIVOS:
    download(arquivo)

print("Download concluído.")