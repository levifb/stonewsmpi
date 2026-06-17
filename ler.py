import pandas as pd


caminho_arquivo = "dados_brutos/socios.SOCIOCSV"
total_uns = 0

print("Iniciando a contagem... Isso pode levar alguns minutos devido ao tamanho do arquivo.")


leitor_chunks = pd.read_csv(
    caminho_arquivo,
    sep=";",
    encoding="latin1",
    header=None,
    dtype=str,
    chunksize=100000 
)


for chunk in leitor_chunks:
    
    total_uns += (chunk[1] == "1").sum()

print(f"Contagem final: Existem {total_uns} registros com o valor '1' na segunda coluna.")
# vamos calcular que porcentagem isso é do total de registros

caminho_arquivo = "dados_brutos/socios.SOCIOCSV"

print("Contando linhas... aguarde.")
total_registros = 0

with open(caminho_arquivo, "r", encoding="latin1") as f:
    for _ in f:
        total_registros += 1

print(f"Total de registros: {total_registros}") 


print(f"Total de registros no arquivo: {total_registros}")
porcentagem = (total_uns / total_registros) * 100  
print(f"Isso representa {porcentagem:.2f}% do total de registros.")
