import os
import csv
import tempfile
from PIL import Image

from utilitario.outros import replace_com_incremento, selecionar_arquivos, calcular_sha256

def executar(entrada, controls, pasta_saida):
    arquivos_imagens = selecionar_arquivos(entrada, "imagem")

    arquivo_saida = "tabela_de_informacoes_de_imagens.csv"
    caminho_saida = os.path.join(pasta_saida, arquivo_saida)

    # Usa a pasta temporária padrão do sistema.
    caminho_tmp = os.path.join(
        tempfile.gettempdir(),
        arquivo_saida + ".tmp"
    )

    total = len(arquivos_imagens)

    if total == 0:
        print("PROGRESS:100", flush=True)
        return

    ultimo_progresso = -1

    with open(
        caminho_tmp,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:

        writer = csv.writer(csvfile, delimiter=";")

        writer.writerow([
            "#",
            "Pasta",
            "Nome do Arquivo",
            "Hash SHA-256",
            "Resolucao",
        ])

        for i, arquivo in enumerate(arquivos_imagens, start=1):

            with Image.open(arquivo) as imagem:
                largura, altura = imagem.size
                resolucao = f"{largura}x{altura}"
            
            hash_sha256 = calcular_sha256(arquivo)

            writer.writerow([
                i,
                os.path.dirname(arquivo),
                os.path.basename(arquivo),
                hash_sha256,
                resolucao,
            ])

            progresso = int((i / total) * 100)

            if progresso != ultimo_progresso:
                print(f"PROGRESS:{progresso}", flush=True)
                ultimo_progresso = progresso

    replace_com_incremento(caminho_tmp, caminho_saida)
