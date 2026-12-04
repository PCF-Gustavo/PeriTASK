print("STATUS:Executando Python...", flush=True)
import sys, json, base64
from pathlib import Path
from utilitario.benchmark import modo_benchmark_pytest, emitir_evento_pytest

def main():
    # =========================
    # MODO BENCHMARK INICIALIZAÇÃO
    # =========================
    emitir_evento_pytest("PERITASK_READY")
    
    # =========================
    # MODO DEBUG (usando depurador da UI do Visual Studio)
    # =========================
    if len(sys.argv) < 3:
        pasta_saida = Path(r"C:\Users\gustavo.gvs\Desktop\teste_PeriTASK")
        # pasta_saida = Path(r"C:\Users\gustavo.gvs\OneDrive - Polícia Federal\PCF Gustavo")
        arquivos = list(Path(pasta_saida).rglob("*"))
        # payload_debug = {"comando_id": "lista_caminhos_txt"}
        # payload_debug = {"comando_id": "videos_csv","controls": {"tipo_tabela": "completa"}}
        # payload_debug = {"comando_id": "espectrograma","controls": {"escala_y": "logaritmica"}}
        # payload_debug = {"comando_id": "espectrograma","controls": {"escala_y": "linear"}}
        # payload_debug = {"comando_id": "detector_copia_cola_cantugba","controls": {"detectores": "AKAZE e SIFT"}}
        # payload_debug = {"comando_id": "detector_copia_cola_peritus","controls": {}}
        # payload_debug = {"comando_id": "detector_copia_cola_patchmatch","controls": {}}
        # payload_debug = {"comando_id": "mp4_atoms","controls": {}}
        # payload_debug = {"comando_id": "mp4_atoms","controls": {"grau_hierarquia": "0"}}
        # payload_debug = {"comando_id": "atoms_comparacao","controls": {}}
        # payload_debug = {"comando_id": "wavelet_noise_residue","controls": {"block_size": "5" ,"sensitivity": "5"}}
        # payload_debug = {"comando_id": "tree_svg"}; pastas = [r"C:\Users\gustavo.gvs\OneDrive - Polícia Federal\PCF Gustavo\Visual Studio\Comparacao_Facial\bases_contexto_imagens\bridfaces_v_2026_xids"]
        # payload_debug = {"comando_id": "imagens_csv"}
        # payload_debug = {"comando_id": "excluir_duplicados"}
        # payload_debug = {"comando_id": "converter_pdf_imagem"}

        payload_base64_from_ui = base64.b64encode(json.dumps(payload_debug).encode("utf-8")).decode("utf-8")
        
    # =========================
    # MODO NORMAL
    # =========================
    else:
        from utilitario.outros import coletar_arquivos_e_pastas
        itens_selecionados = sys.argv[1].split("|")
        payload_base64_from_ui = sys.argv[2]
        arquivos, pastas, pasta_saida = coletar_arquivos_e_pastas(itens_selecionados)
        pasta_saida = Path(pasta_saida)

    # =========================
    # MODO BENCHMARK APP_EXE E ENGINE_PYTHON
    # =========================
    if modo_benchmark_pytest():
        import os
        pasta_saida = Path(os.getenv("USERPROFILE")) / "Desktop" / "PeriTASK_pytest"

    # =========================
    # ROTEAMENTO
    # =========================
    from utilitario.executor_comando import processar_payload

    if json.loads(base64.b64decode(payload_base64_from_ui).decode("utf-8")).get("comando_id") == "tree_svg":
        entrada = pastas
    else:
        entrada = arquivos

    pasta_saida.mkdir(parents=True, exist_ok=True)
    processar_payload(entrada, payload_base64_from_ui,  pasta_saida)

if __name__ == "__main__":
    main()