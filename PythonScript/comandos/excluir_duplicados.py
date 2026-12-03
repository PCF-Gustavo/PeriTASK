import os
import csv
import tempfile

from utilitario.outros import replace_com_incremento, selecionar_arquivos, calcular_sha256


def executar(entrada, controls, pasta_saida):
    arquivos = selecionar_arquivos(entrada)

    arquivo_log = "log_de_arquivos_duplicados_excluidos.csv"
    caminho_log = os.path.join(pasta_saida, arquivo_log)
    caminho_log_tmp = os.path.join(tempfile.gettempdir(), arquivo_log + ".tmp")

    os.makedirs(pasta_saida, exist_ok=True)

    total = len(arquivos)
    ultimo_progresso = -1
    arquivos_por_hash = {}

    quantidade_preservados = 0
    quantidade_duplicados = 0
    quantidade_excluidos = 0
    quantidade_erros = 0

    with open(caminho_log_tmp, "w", newline="", encoding="utf-8-sig") as logfile:
        writer = csv.writer(logfile, delimiter=";")

        writer.writerow(["#", "Status", "Hash SHA-256", "Arquivo preservado", "Arquivo duplicado", "Detalhes"])

        if total == 0:
            print("PROGRESS:100", flush=True)

        for i, arquivo in enumerate(arquivos, start=1):
            caminho_arquivo = os.path.abspath(arquivo)

            try:
                hash_sha256 = calcular_sha256(caminho_arquivo)

                if hash_sha256 not in arquivos_por_hash:
                    arquivos_por_hash[hash_sha256] = caminho_arquivo
                    quantidade_preservados += 1
                else:
                    arquivo_preservado = arquivos_por_hash[hash_sha256]
                    quantidade_duplicados += 1

                    if os.path.normcase(caminho_arquivo) == os.path.normcase(arquivo_preservado):
                        writer.writerow([
                            quantidade_duplicados,
                            "IGNORADO",
                            hash_sha256,
                            arquivo_preservado,
                            caminho_arquivo,
                            "O mesmo caminho apareceu mais de uma vez na lista de entrada."
                        ])
                    else:
                        try:
                            os.remove(caminho_arquivo)
                            quantidade_excluidos += 1

                            writer.writerow([
                                quantidade_duplicados,
                                "EXCLUIDO",
                                hash_sha256,
                                arquivo_preservado,
                                caminho_arquivo,
                                "Arquivo duplicado excluido com sucesso."
                            ])
                        except OSError as erro:
                            quantidade_erros += 1

                            writer.writerow([
                                quantidade_duplicados,
                                "ERRO",
                                hash_sha256,
                                arquivo_preservado,
                                caminho_arquivo,
                                str(erro)
                            ])

                    logfile.flush()

            except (OSError, ValueError) as erro:
                quantidade_erros += 1

                writer.writerow([
                    "",
                    "ERRO DE LEITURA",
                    "",
                    "",
                    caminho_arquivo,
                    str(erro)
                ])

                logfile.flush()

            progresso = int((i / total) * 100)

            if progresso != ultimo_progresso:
                print(f"PROGRESS:{progresso}", flush=True)
                ultimo_progresso = progresso

        writer.writerow([])
        writer.writerow(["RESUMO"])
        writer.writerow(["Arquivos analisados", total])
        writer.writerow(["Arquivos unicos preservados", quantidade_preservados])
        writer.writerow(["Duplicidades encontradas", quantidade_duplicados])
        writer.writerow(["Arquivos excluidos", quantidade_excluidos])
        writer.writerow(["Erros encontrados", quantidade_erros])

    replace_com_incremento(caminho_log_tmp, caminho_log)