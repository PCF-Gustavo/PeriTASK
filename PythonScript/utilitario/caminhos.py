from pathlib import Path
import sys
import json

def obter_pasta_raiz():
    exe_path = Path(sys.argv[0])

    # Se for um executável real
    if exe_path.suffix == ".exe":
        return exe_path.parent

    # Caso contrário, está rodando como script
    # return Path(__file__).parent.parent.parent
    return Path(__file__).resolve().parents[2]

pasta_compartilhada = obter_pasta_raiz() / "Compartilhado"

def carregar_json_compartilhado(nome_arquivo):
    
    caminho = pasta_compartilhada / nome_arquivo

    with caminho.open(encoding="utf-8-sig") as f:
        return json.load(f)