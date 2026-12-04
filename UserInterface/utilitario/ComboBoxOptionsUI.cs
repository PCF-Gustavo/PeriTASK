using System.Windows.Controls;

namespace UserInterface
{
    public static class ComboBoxOptionsUI
    {
        public static ComandosConfig Configurar(
            ComboBox comboBox,
            IEnumerable<string> itensSelecionados)
        {
            // Carrega todos os comandos do catálogo.
            ComandosConfig catalogo =
                ComboBoxOptions.Carregar();

#if DEBUG
            // Em Debug, mostra todos os comandos para facilitar
            // o desenvolvimento e os testes da interface.
            List<ComboBoxOption> comandosCompativeis =
                catalogo.comandos.ToList();
#else
            // Em Release, coleta os arquivos selecionados diretamente
            // e os encontrados dentro das pastas selecionadas.
            EntradasColetadas entradasColetadas =
                Entradas.ColetarArquivosEPastas(
                    itensSelecionados
                );

            // Obtém os tipos existentes na seleção.
            //
            // Exemplos:
            // arquivo, pasta, imagem, imagem_png,
            // video, video_mp4
            HashSet<string> tiposEncontrados =
                Entradas.ObterTiposEncontrados(
                    entradasColetadas
                );

            // Mostra o comando quando pelo menos um dos tipos
            // aceitos por ele existe entre as entradas coletadas.
            List<ComboBoxOption> comandosCompativeis =
                catalogo.comandos
                    .Where(comando =>
                        ComandoEhCompativel(
                            comando,
                            tiposEncontrados
                        )
                    )
                    .ToList();
#endif

            comboBox.ItemsSource = comandosCompativeis;
            comboBox.DisplayMemberPath = "label";

            if (comandosCompativeis.Count > 0)
            {
                comboBox.SelectedIndex = 0;
                comboBox.IsEnabled = true;
            }
            else
            {
                comboBox.SelectedIndex = -1;
                comboBox.IsEnabled = false;
            }

            return new ComandosConfig
            {
                comandos = comandosCompativeis
            };
        }

        private static bool ComandoEhCompativel(
            ComboBoxOption comando,
            HashSet<string> tiposEncontrados)
        {
            if (comando.input_types == null ||
                comando.input_types.Count == 0)
            {
                // Em Release, comando sem input_types não aparece.
                return false;
            }

            return comando.input_types.Any(
                tipoAceito =>
                    !string.IsNullOrWhiteSpace(tipoAceito) &&
                    tiposEncontrados.Contains(
                        tipoAceito.Trim()
                    )
            );
        }
    }
}