using System.IO;

namespace UserInterface
{
    /// <summary>
    /// Representa o conteúdo de tipos_entrada.json.
    /// </summary>
    public class TiposEntradaConfig
    {
        public Dictionary<string, List<string>> extension_types
        {
            get;
            set;
        } = new();
    }

    /// <summary>
    /// Resultado da coleta dos itens selecionados.
    /// </summary>
    public class EntradasColetadas
    {
        /// <summary>
        /// Arquivos selecionados diretamente ou encontrados
        /// dentro das pastas selecionadas.
        /// </summary>
        public List<string> arquivos { get; set; } = new();

        /// <summary>
        /// Somente as pastas selecionadas diretamente.
        /// </summary>
        public List<string> pastas { get; set; } = new();
    }

    public static class Entradas
    {
        private static readonly TiposEntradaConfig Configuracao =
            Caminhos.CarregarJsonCompartilhado<TiposEntradaConfig>(
                "tipos_entrada.json"
            );

        /// <summary>
        /// Extensões carregadas de tipos_entrada.json.
        /// Os nomes dos tipos e as extensões ignoram diferenças
        /// entre letras maiúsculas e minúsculas.
        /// </summary>
        public static readonly Dictionary<string, HashSet<string>>
            EXTENSOES =
                Configuracao.extension_types.ToDictionary(
                    item => item.Key.Trim(),
                    item => item.Value
                        .Select(NormalizarExtensao)
                        .Where(extensao =>
                            !string.IsNullOrEmpty(extensao))
                        .ToHashSet(
                            StringComparer.OrdinalIgnoreCase
                        ),
                    StringComparer.OrdinalIgnoreCase
                );

        /// <summary>
        /// Coleta os arquivos selecionados diretamente e os
        /// arquivos existentes dentro das pastas selecionadas.
        ///
        /// A lista de pastas contém apenas as pastas selecionadas
        /// diretamente, não todas as subpastas encontradas.
        /// </summary>
        public static EntradasColetadas ColetarArquivosEPastas(
            IEnumerable<string> itensSelecionados)
        {
            var arquivos = new HashSet<string>(
                StringComparer.OrdinalIgnoreCase
            );

            var pastas = new HashSet<string>(
                StringComparer.OrdinalIgnoreCase
            );

            foreach (
                string item in itensSelecionados
                    ?? Enumerable.Empty<string>())
            {
                if (string.IsNullOrWhiteSpace(item))
                    continue;

                // Ignora caminhos virtuais do Windows Explorer.
                if (item.StartsWith(
                        "::",
                        StringComparison.OrdinalIgnoreCase) ||
                    item.StartsWith(
                        "shell:",
                        StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }

                string caminho;

                try
                {
                    caminho = Path.GetFullPath(item);
                }
                catch (
                    Exception ex) when (
                        ex is ArgumentException ||
                        ex is NotSupportedException ||
                        ex is PathTooLongException)
                {
                    continue;
                }

                if (!File.Exists(caminho) &&
                    !Directory.Exists(caminho))
                {
                    continue;
                }

                if (EhAtalho(caminho))
                    continue;

                if (Directory.Exists(caminho))
                {
                    // Registra apenas a pasta selecionada
                    // diretamente.
                    pastas.Add(caminho);

                    // Coleta os arquivos dessa pasta e de
                    // suas subpastas.
                    ColetarArquivosRecursivamente(
                        caminho,
                        arquivos
                    );
                }
                else if (File.Exists(caminho))
                {
                    arquivos.Add(caminho);
                }
            }

            return new EntradasColetadas
            {
                arquivos = arquivos
                    .OrderBy(
                        caminho => caminho,
                        StringComparer.OrdinalIgnoreCase
                    )
                    .ToList(),

                pastas = pastas
                    .OrderBy(
                        caminho => caminho,
                        StringComparer.OrdinalIgnoreCase
                    )
                    .ToList()
            };
        }

        /// <summary>
        /// Retorna todos os tipos associados a um arquivo.
        ///
        /// Exemplos:
        /// foto.png  -> arquivo, imagem, imagem_png
        /// video.mp4 -> arquivo, video, video_mp4
        /// texto.txt -> arquivo
        /// </summary>
        public static HashSet<string> ObterTiposDoArquivo(
            string caminhoArquivo)
        {
            var tipos = new HashSet<string>(
                StringComparer.OrdinalIgnoreCase
            );

            if (string.IsNullOrWhiteSpace(caminhoArquivo) ||
                !File.Exists(caminhoArquivo))
            {
                return tipos;
            }

            tipos.Add("arquivo");

            string extensao = NormalizarExtensao(
                Path.GetExtension(caminhoArquivo)
            );

            foreach (var tipo in EXTENSOES)
            {
                if (tipo.Value.Contains(extensao))
                    tipos.Add(tipo.Key);
            }

            return tipos;
        }

        /// <summary>
        /// Retorna todos os tipos encontrados nas entradas
        /// coletadas.
        ///
        /// "pasta" é adicionado quando ao menos uma pasta tiver
        /// sido selecionada diretamente.
        /// </summary>
        public static HashSet<string> ObterTiposEncontrados(
            EntradasColetadas entradas)
        {
            var tiposEncontrados = new HashSet<string>(
                StringComparer.OrdinalIgnoreCase
            );

            if (entradas.pastas.Count > 0)
                tiposEncontrados.Add("pasta");

            foreach (string arquivo in entradas.arquivos)
            {
                tiposEncontrados.UnionWith(
                    ObterTiposDoArquivo(arquivo)
                );
            }

            return tiposEncontrados;
        }

        private static void ColetarArquivosRecursivamente(
            string pasta,
            HashSet<string> arquivos)
        {
            try
            {
                foreach (
                    string arquivo
                    in Directory.EnumerateFiles(pasta))
                {
                    try
                    {
                        if (File.Exists(arquivo) &&
                            !EhAtalho(arquivo))
                        {
                            arquivos.Add(arquivo);
                        }
                    }
                    catch (
                        Exception ex) when (
                            ex is UnauthorizedAccessException ||
                            ex is IOException)
                    {
                        // Ignora somente o arquivo inacessível.
                    }
                }

                foreach (
                    string subpasta
                    in Directory.EnumerateDirectories(pasta))
                {
                    // Equivale ao followlinks=False do os.walk.
                    if (EhLinkOuPontoDeAnalise(subpasta))
                        continue;

                    ColetarArquivosRecursivamente(
                        subpasta,
                        arquivos
                    );
                }
            }
            catch (
                Exception ex) when (
                    ex is UnauthorizedAccessException ||
                    ex is IOException)
            {
                // Ignora a pasta inacessível e mantém o que
                // já foi coletado.
            }
        }

        private static bool EhAtalho(string caminho)
        {
            return string.Equals(
                Path.GetExtension(caminho),
                ".lnk",
                StringComparison.OrdinalIgnoreCase
            );
        }

        private static bool EhLinkOuPontoDeAnalise(
            string caminho)
        {
            try
            {
                FileAttributes atributos =
                    File.GetAttributes(caminho);

                return atributos.HasFlag(
                    FileAttributes.ReparsePoint
                );
            }
            catch (
                Exception ex) when (
                    ex is UnauthorizedAccessException ||
                    ex is IOException)
            {
                // Se não for possível verificar com segurança,
                // não percorre a subpasta.
                return true;
            }
        }

        private static string NormalizarExtensao(
            string? extensao)
        {
            if (string.IsNullOrWhiteSpace(extensao))
                return string.Empty;

            string resultado = extensao
                .Trim()
                .ToLowerInvariant();

            if (!resultado.StartsWith('.'))
                resultado = "." + resultado;

            return resultado;
        }
    }
}