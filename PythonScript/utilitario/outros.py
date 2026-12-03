import os
import hashlib
from pathlib import Path

def coletar_arquivos_e_pastas(itens_selecionados):
    itens_selecionados = list(itens_selecionados)

    arquivos = set()
    pastas = []

    for item in itens_selecionados:
        if not item:
            continue

        if item.startswith(("::", "shell:")):
            continue

        caminho = os.path.abspath(item)

        if not os.path.exists(caminho):
            continue

        if caminho.lower().endswith(".lnk"):
            continue

        if os.path.isdir(caminho):
            # Registra somente as pastas selecionadas diretamente.
            pastas.append(caminho)

            # Coleta recursivamente os arquivos existentes.
            for raiz, _, nomes in os.walk(
                caminho,
                followlinks=False,
                onerror=lambda e: None
            ):
                for nome in nomes:
                    arquivo = os.path.join(raiz, nome)

                    if os.path.isfile(arquivo):
                        arquivos.add(arquivo)

        elif os.path.isfile(caminho):
            arquivos.add(caminho)

    arquivos = sorted(arquivos)
    pastas = sorted(set(pastas))

    # ========================================================
    # DEFINE A PASTA DE SAÍDA
    # ========================================================

    pasta_saida = None

    # Uma única pasta selecionada, mesmo que esteja vazia.
    if len(pastas) == 1:
        pasta_saida = os.path.dirname(pastas[0])

    # Duas ou mais pastas selecionadas.
    elif len(pastas) > 1:
        try:
            pasta_saida = os.path.commonpath(pastas)
        except ValueError:
            # Por exemplo, pastas localizadas em unidades diferentes.
            pasta_saida = os.path.dirname(pastas[0])

    # Nenhuma pasta selecionada, mas existem arquivos.
    elif arquivos:
        try:
            pasta_saida = os.path.commonpath(arquivos)
        except ValueError:
            pasta_saida = os.path.dirname(arquivos[0])

        # Se o caminho comum for um arquivo, usa sua pasta.
        if os.path.isfile(pasta_saida):
            pasta_saida = os.path.dirname(pasta_saida)

    return arquivos, pastas, pasta_saida


def calcular_sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(8192), b""):
            h.update(bloco)
    return h.hexdigest()


def replace_com_incremento(caminho_tmp, caminho_saida):
    try:
        os.replace(caminho_tmp, caminho_saida)
        return caminho_saida
    except PermissionError:
        base, ext = os.path.splitext(caminho_saida)
        contador = 1

        while True:
            novo_caminho = f"{base}({contador}){ext}"
            try:
                os.replace(caminho_tmp, novo_caminho)
                return novo_caminho
            except PermissionError:
                contador += 1

EXTENSOES = {
    "video": {
        ".avi", ".mp4", ".mkv", ".mov", ".wmv", ".flv",
        ".mpeg", ".mpg", ".webm", ".dav", ".m4v",
        ".3gp", ".ts", ".vob"
    },
    "video_mp4": {
        ".mp4",  ".mov", ".m4v", ".3gp"
    },
    "audio": {
        ".mp3", ".wav", ".aac", ".m4a", ".flac", ".ogg",
        ".wma", ".opus", ".amr", ".aiff", ".aif", ".ac3"
    },
    "imagem": {
        ".jpg", ".jpeg", ".png", ".bmp", ".gif",
        ".tif", ".tiff", ".webp", ".heic", ".heif"
    },
    "imagem_png": {
        ".png"
    }
}


def selecionar_arquivos(entrada, tipos = None):
    if tipos is None:
        return [entry for entry in entrada if Path(entry).is_file()]

    if isinstance(tipos, str):
        tipos = [tipos]
    extensoes = set().union(*(EXTENSOES.get(tipo.lower(), set()) for tipo in tipos))
    return [entry for entry in entrada if Path(entry).suffix.lower() in extensoes]

def filtrar_arquivos(
    arquivos,
    prefixo=None,
    sufixo=None,
    extensao=None
):
    """
    Remove arquivos que satisfaçam TODOS os filtros informados.

    Os parâmetros são opcionais:
    - prefixo: início do nome do arquivo
    - sufixo: final do nome do arquivo (sem extensão)
    - extensao: extensão do arquivo

    Exemplos:
    prefixo="tmp_"
    sufixo="_editada"
    extensao=".jpg"
    """

    if extensao:
        extensao = extensao.lower()
        if not extensao.startswith("."):
            extensao = "." + extensao

    resultado = []

    for arq in arquivos:
        path = Path(arq)

        nome = path.stem.lower()
        ext = path.suffix.lower()

        filtros = []

        if prefixo is not None:
            filtros.append(nome.startswith(prefixo.lower()))

        if sufixo is not None:
            filtros.append(nome.endswith(sufixo.lower()))

        if extensao is not None:
            filtros.append(ext == extensao)

        # Remove somente se TODOS os filtros forem satisfeitos
        if filtros and all(filtros):
            continue

        resultado.append(arq)

    return resultado

def ler_imagem_bgr(caminho_imagem: str):
    import cv2
    import numpy as np

    caminho = Path(caminho_imagem)

    if not caminho.exists():
        raise FileNotFoundError(
            f"Arquivo de imagem não encontrado: {caminho}"
        )

    if not caminho.is_file():
        raise IsADirectoryError(
            f"O caminho informado não corresponde a um arquivo: {caminho}"
        )

    try:
        dados_imagem = np.fromfile(
            str(caminho),
            dtype=np.uint8,
        )
    except PermissionError as exc:
        raise PermissionError(
            f"Sem permissão para acessar a imagem: {caminho}"
        ) from exc
    except OSError as exc:
        raise RuntimeError(
            f"Não foi possível acessar o arquivo de imagem: {caminho}"
        ) from exc

    if dados_imagem.size == 0:
        raise RuntimeError(
            f"O arquivo de imagem está vazio: {caminho}"
        )

    try:
        imagem_bgr = cv2.imdecode(
            dados_imagem,
            cv2.IMREAD_COLOR,
        )
    except cv2.error as exc:
        raise RuntimeError(
            f"O OpenCV não conseguiu decodificar a imagem: {caminho}"
        ) from exc

    if imagem_bgr is None:
        raise RuntimeError(
            f"O arquivo foi lido, mas não foi reconhecido como uma "
            f"imagem válida pelo OpenCV: {caminho}"
        )

    return imagem_bgr