import os
import tempfile

import fitz

from utilitario.outros import replace_com_incremento, selecionar_arquivos


def normalizar_dpi(valor, padrao=300):
    try:
        dpi = int(valor)
    except (TypeError, ValueError):
        dpi = padrao

    if dpi <= 0:
        dpi = padrao

    return dpi


def normalizar_extensao(valor):
    if valor is None:
        return "png"

    valor = str(valor).strip().lower()

    if valor in (
        "jpg 90%",
        "jpeg 90%",
        "jpg",
        "jpeg"
    ):
        return "jpg"

    return "png"


def executar(entrada, controls, pasta_saida):
    arquivos_pdf = [str(a) for a in (entrada or []) if str(a).lower().endswith(".pdf")]

    dpi = normalizar_dpi(controls.get("dpí"))
    extensao = normalizar_extensao(controls.get("entensao "))

    documentos = []
    total_paginas = 0

    # Verifica previamente a quantidade de páginas de cada PDF.
    # Isso permite calcular o progresso considerando todas as páginas.
    for arquivo_pdf in arquivos_pdf:
        try:
            with fitz.open(arquivo_pdf) as documento:
                quantidade_paginas = documento.page_count

            if quantidade_paginas <= 0:
                print(
                    f"STATUS:PDF sem páginas: "
                    f"{os.path.basename(arquivo_pdf)}",
                    flush=True
                )
                continue

            documentos.append(
                (
                    arquivo_pdf,
                    quantidade_paginas
                )
            )

            total_paginas += quantidade_paginas

        except Exception as exc:
            print(
                f"STATUS:Falha ao abrir o PDF "
                f"{os.path.basename(arquivo_pdf)}: {exc}",
                flush=True
            )

    if total_paginas == 0:
        print("PROGRESS:100", flush=True)
        return

    paginas_processadas = 0
    ultimo_progresso = -1

    for indice_pdf, (arquivo_pdf, quantidade_paginas) in enumerate(
        documentos,
        start=1
    ):
        nome_original_pdf = os.path.basename(arquivo_pdf)
        nome_pdf_sem_extensao = os.path.splitext(nome_original_pdf)[0]

        quantidade_digitos = len(str(quantidade_paginas))

        if quantidade_paginas > 1:
            pasta_documento = os.path.join(
                pasta_saida,
                nome_pdf_sem_extensao
            )

            os.makedirs(
                pasta_documento,
                exist_ok=True
            )
        else:
            pasta_documento = pasta_saida

        try:
            with fitz.open(arquivo_pdf) as documento:
                for indice_pagina in range(quantidade_paginas):
                    numero_pagina = indice_pagina + 1

                    numero_formatado = str(numero_pagina).zfill(
                        quantidade_digitos
                    )

                    nome_saida = (
                        f"pg{numero_formatado}_"
                        f"{nome_pdf_sem_extensao}."
                        f"{extensao}"
                    )

                    caminho_saida = os.path.join(
                        pasta_documento,
                        nome_saida
                    )

                    nome_tmp = (
                        f"pdf_para_imagem_"
                        f"{os.getpid()}_"
                        f"{indice_pdf}_"
                        f"{numero_pagina}."
                        f"{extensao}"
                    )

                    caminho_tmp = os.path.join(
                        tempfile.gettempdir(),
                        nome_tmp
                    )

                    try:
                        pagina = documento.load_page(indice_pagina)

                        matriz = fitz.Matrix(
                            dpi / 72.0,
                            dpi / 72.0
                        )

                        if extensao == "jpg":
                            pixmap = pagina.get_pixmap(
                                matrix=matriz,
                                colorspace=fitz.csRGB,
                                alpha=False
                            )

                            pixmap.pil_save(
                                caminho_tmp,
                                format="JPEG",
                                quality=90,
                                optimize=False
                            )
                        else:
                            pixmap = pagina.get_pixmap(
                                matrix=matriz,
                                colorspace=fitz.csRGB,
                                alpha=False
                            )

                            pixmap.save(caminho_tmp)

                        replace_com_incremento(
                            caminho_tmp,
                            caminho_saida
                        )

                    except Exception as exc:
                        print(
                            f"STATUS:Falha ao gerar a página "
                            f"{numero_pagina} de "
                            f"{nome_original_pdf}: {exc}",
                            flush=True
                        )

                        try:
                            if os.path.exists(caminho_tmp):
                                os.remove(caminho_tmp)
                        except OSError:
                            pass

                    finally:
                        paginas_processadas += 1

                        progresso = int(
                            (
                                paginas_processadas
                                / total_paginas
                            )
                            * 100
                        )

                        if progresso != ultimo_progresso:
                            print(
                                f"PROGRESS:{progresso}",
                                flush=True
                            )

                            ultimo_progresso = progresso

        except Exception as exc:
            print(
                f"STATUS:Falha durante o processamento de "
                f"{nome_original_pdf}: {exc}",
                flush=True
            )

            paginas_restantes = (
                quantidade_paginas
                - (
                    paginas_processadas
                    % quantidade_paginas
                )
            )

            if paginas_restantes != quantidade_paginas:
                paginas_processadas += paginas_restantes

    if ultimo_progresso != 100:
        print("PROGRESS:100", flush=True)