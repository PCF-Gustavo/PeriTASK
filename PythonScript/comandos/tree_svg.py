import os
from pathlib import Path
import svgwrite

from utilitario.outros import replace_com_incremento


# ============================================================
# CONFIGURAÇÃO VISUAL
# ============================================================

ALTURA_LINHA = 17
LARGURA_MINIMA = 120
LARGURA_MAXIMA = 320
PADDING_X = 14
PADDING_Y = 8

ESPACO_HORIZONTAL = 25
ESPACO_VERTICAL = 55
MARGEM = 10

RAIO_CAIXA = 8
COR_FUNDO = "white"
COR_BORDA = "black"
COR_TEXTO = "black"
COR_CONECTOR = "black"
FONTE = "Times New Roman"
FONTE_TAMANHO = 12


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def obter_itens(caminho):
    try:
        itens = list(Path(caminho).iterdir())
    except PermissionError:
        return []

    itens = [item for item in itens if not item.name.startswith(".")]
    itens.sort(key=lambda item: (not item.is_dir(), item.name.lower()))
    return itens


def construir_arvore(caminho, incluir_arquivos):
    caminho = Path(caminho)
    no = {"nome": caminho.name, "caminho": caminho, "tipo": "pasta", "filhos": []}

    for item in obter_itens(caminho):
        if item.is_dir():
            no["filhos"].append(construir_arvore(item, incluir_arquivos))
        elif incluir_arquivos:
            no["filhos"].append({"nome": item.name, "caminho": item, "tipo": "arquivo", "filhos": []})

    return no


def quebrar_texto(texto, largura_maxima=45):
    palavras = texto.split()
    if not palavras:
        return [""]

    linhas = []
    linha = palavras[0]

    for palavra in palavras[1:]:
        if len(linha) + 1 + len(palavra) <= largura_maxima:
            linha += " " + palavra
        else:
            linhas.append(linha)
            linha = palavra

    linhas.append(linha)
    return linhas


def preparar_dimensoes(no):
    no["linhas"] = quebrar_texto(no["nome"])

    maior_linha = max(len(linha) for linha in no["linhas"])

    largura = max(LARGURA_MINIMA, maior_linha * 7 + PADDING_X * 2)
    largura = min(largura, LARGURA_MAXIMA)

    if largura >= LARGURA_MAXIMA and maior_linha * 7 + PADDING_X * 2 > LARGURA_MAXIMA:
        no["linhas"] = quebrar_texto(no["nome"], 38)
        maior_linha = max(len(linha) for linha in no["linhas"])

    no["largura"] = max(LARGURA_MINIMA, min(LARGURA_MAXIMA, maior_linha * 7 + PADDING_X * 2))
    no["altura"] = len(no["linhas"]) * ALTURA_LINHA + PADDING_Y * 2

    for filho in no["filhos"]:
        preparar_dimensoes(filho)


# ============================================================
# GERAÇÃO DO SVG
# ============================================================

def gerar_svg(arvore, caminho_svg):
    preparar_dimensoes(arvore)

    posicoes = {}
    cursor_x = [0]

    def calcular_posicoes(no, nivel=0):
        largura = no["largura"]

        if not no["filhos"]:
            x = cursor_x[0] + largura / 2
            cursor_x[0] += largura + ESPACO_HORIZONTAL
        else:
            filhos_x = [calcular_posicoes(filho, nivel + 1) for filho in no["filhos"]]
            x = (filhos_x[0] + filhos_x[-1]) / 2

            esquerda = x - largura / 2
            direita = x + largura / 2

            if esquerda < cursor_x[0] - (largura + ESPACO_HORIZONTAL):
                deslocamento = cursor_x[0] - (largura + ESPACO_HORIZONTAL) - esquerda
                x += deslocamento

        y = MARGEM + nivel * (max(no["altura"], ALTURA_LINHA + PADDING_Y * 2) + ESPACO_VERTICAL)
        posicoes[id(no)] = [x, y]
        return x

    calcular_posicoes(arvore)

    # --------------------------------------------------------
    # Ajusta verticalmente de acordo com a altura de cada nível
    # --------------------------------------------------------

    niveis = {}

    def coletar_niveis(no, nivel=0):
        niveis.setdefault(nivel, []).append(no)
        for filho in no["filhos"]:
            coletar_niveis(filho, nivel + 1)

    coletar_niveis(arvore)

    alturas_niveis = {
        nivel: max(no["altura"] for no in nos)
        for nivel, nos in niveis.items()
    }

    y_atual = MARGEM

    for nivel in sorted(alturas_niveis):
        altura_nivel = alturas_niveis[nivel]

        for no in niveis[nivel]:
            posicoes[id(no)][1] = y_atual + altura_nivel / 2

        y_atual += altura_nivel + ESPACO_VERTICAL

    # --------------------------------------------------------
    # Ajusta horizontalmente para evitar sobreposição
    # --------------------------------------------------------

    def ajustar_horizontal(no):
        for filho in no["filhos"]:
            ajustar_horizontal(filho)

        if not no["filhos"]:
            return

        primeiro = posicoes[id(no["filhos"][0])][0]
        ultimo = posicoes[id(no["filhos"][-1])][0]
        posicoes[id(no)][0] = (primeiro + ultimo) / 2

    ajustar_horizontal(arvore)

    # --------------------------------------------------------
    # Determina limites reais do conteúdo
    # --------------------------------------------------------

    min_x = float("inf")
    max_x = float("-inf")
    min_y = float("inf")
    max_y = float("-inf")

    for no_id, (x, y) in posicoes.items():
        no = next(
            no for nivel_nos in niveis.values()
            for no in nivel_nos
            if id(no) == no_id
        )

        min_x = min(min_x, x - no["largura"] / 2)
        max_x = max(max_x, x + no["largura"] / 2)
        min_y = min(min_y, y - no["altura"] / 2)
        max_y = max(max_y, y + no["altura"] / 2)

    largura = max_x - min_x + MARGEM * 2
    altura = max_y - min_y + MARGEM * 2

    # --------------------------------------------------------
    # Desloca tudo para começar exatamente na margem
    # --------------------------------------------------------

    deslocamento_x = MARGEM - min_x
    deslocamento_y = MARGEM - min_y

    for posicao in posicoes.values():
        posicao[0] += deslocamento_x
        posicao[1] += deslocamento_y

    dwg = svgwrite.Drawing(filename=caminho_svg, size=(largura, altura), viewBox=f"0 0 {largura} {altura}")

    dwg.add(dwg.rect(insert=(0, 0), size=(largura, altura), fill="white"))

    # --------------------------------------------------------
    # Conectores
    # --------------------------------------------------------

    def desenhar_conectores(no):
        x_pai, y_pai = posicoes[id(no)]
        base_pai = y_pai + no["altura"] / 2

        for filho in no["filhos"]:
            x_filho, y_filho = posicoes[id(filho)]
            topo_filho = y_filho - filho["altura"] / 2
            y_meio = (base_pai + topo_filho) / 2

            dwg.add(dwg.line(
                start=(x_pai, base_pai),
                end=(x_pai, y_meio),
                stroke=COR_CONECTOR,
                stroke_width=1.5,
            ))

            dwg.add(dwg.line(
                start=(x_pai, y_meio),
                end=(x_filho, y_meio),
                stroke=COR_CONECTOR,
                stroke_width=1.5,
            ))

            dwg.add(dwg.line(
                start=(x_filho, y_meio),
                end=(x_filho, topo_filho),
                stroke=COR_CONECTOR,
                stroke_width=1.5,
            ))

            desenhar_conectores(filho)

    desenhar_conectores(arvore)

    # --------------------------------------------------------
    # Nós
    # --------------------------------------------------------

    def desenhar_no(no):
        x, y = posicoes[id(no)]
        largura_caixa = no["largura"]
        altura_caixa = no["altura"]

        dwg.add(dwg.rect(
            insert=(x - largura_caixa / 2, y - altura_caixa / 2),
            size=(largura_caixa, altura_caixa),
            rx=RAIO_CAIXA,
            ry=RAIO_CAIXA,
            fill=COR_FUNDO,
            stroke=COR_BORDA,
            stroke_width=1.5,
        ))

        primeira_linha_y = y - ((len(no["linhas"]) - 1) * ALTURA_LINHA) / 2 + 4

        for i, linha in enumerate(no["linhas"]):
            dwg.add(dwg.text(
                linha,
                insert=(x, primeira_linha_y + i * ALTURA_LINHA),
                text_anchor="middle",
                font_family=FONTE,
                font_size=FONTE_TAMANHO,
                fill=COR_TEXTO,
            ))

        for filho in no["filhos"]:
            desenhar_no(filho)

    desenhar_no(arvore)

    dwg.save()


# ============================================================
# FUNÇÃO PRINCIPAL
# ============================================================

def executar(entrada, controls, pasta_saida):
    arquivo_saida = "arvore_pastas.svg"

    if not entrada:
        print("PROGRESS:100", flush=True)
        return

    incluir_arquivos = controls.get("incluir_arquivos", False)

    total = len(entrada)
    ultimo_progresso = -1

    for i, pasta in enumerate(entrada, start=1):
        pasta = Path(pasta).resolve()

        if not pasta.exists() or not pasta.is_dir():
            continue

        caminho_tmp = os.path.join(os.getenv("TEMP"), arquivo_saida + ".tmp")
        caminho_saida = os.path.join(pasta_saida, arquivo_saida)

        arvore = construir_arvore(pasta, incluir_arquivos)
        gerar_svg(arvore, caminho_tmp)

        replace_com_incremento(caminho_tmp, caminho_saida)

        progresso = int((i / total) * 100)

        if progresso != ultimo_progresso:
            print(f"PROGRESS:{progresso}", flush=True)
            ultimo_progresso = progresso

    print("PROGRESS:100", flush=True)