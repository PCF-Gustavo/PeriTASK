using System.IO;
using System.Text;
using System.Text.Json;

namespace UserInterface
{
    public static class Caminhos
    {
        private static readonly JsonSerializerOptions OpcoesJson =
            new()
            {
                PropertyNameCaseInsensitive = true
            };

        /// <summary>
        /// Pasta em que o executável da UserInterface está sendo executado.
        /// </summary>
        public static string PastaRaiz =>
            AppContext.BaseDirectory;

        /// <summary>
        /// Pasta Compartilhado localizada ao lado do executável.
        /// </summary>
        public static string PastaCompartilhada =>
            Path.Combine(
                PastaRaiz,
                "Compartilhado"
            );

        /// <summary>
        /// Carrega e desserializa um JSON da pasta Compartilhado.
        /// </summary>
        public static T CarregarJsonCompartilhado<T>(
            string nomeArquivo)
        {
            if (string.IsNullOrWhiteSpace(nomeArquivo))
            {
                throw new ArgumentException(
                    "O nome do arquivo JSON não foi informado.",
                    nameof(nomeArquivo)
                );
            }

            // Impede o recebimento de caminhos como:
            // ..\outra-pasta\arquivo.json
            if (Path.GetFileName(nomeArquivo) != nomeArquivo)
            {
                throw new ArgumentException(
                    "Informe somente o nome do arquivo, sem pastas.",
                    nameof(nomeArquivo)
                );
            }

            if (!string.Equals(
                    Path.GetExtension(nomeArquivo),
                    ".json",
                    StringComparison.OrdinalIgnoreCase))
            {
                throw new ArgumentException(
                    "O arquivo compartilhado deve ter extensão .json.",
                    nameof(nomeArquivo)
                );
            }

            string caminho = Path.Combine(
                PastaCompartilhada,
                nomeArquivo
            );

            if (!File.Exists(caminho))
            {
                throw new FileNotFoundException(
                    $"Arquivo compartilhado não encontrado: {caminho}",
                    caminho
                );
            }

            try
            {
                string json = File.ReadAllText(
                    caminho,
                    new UTF8Encoding(
                        encoderShouldEmitUTF8Identifier: false,
                        throwOnInvalidBytes: true
                    )
                );

                return JsonSerializer.Deserialize<T>(
                    json,
                    OpcoesJson
                ) ?? throw new JsonException(
                    $"O arquivo '{nomeArquivo}' não contém "
                    + "um objeto JSON válido."
                );
            }
            catch (JsonException ex)
            {
                throw new InvalidDataException(
                    $"JSON inválido em '{caminho}': {ex.Message}",
                    ex
                );
            }
            catch (DecoderFallbackException ex)
            {
                throw new InvalidDataException(
                    $"O arquivo não contém UTF-8 válido: {caminho}",
                    ex
                );
            }
        }

        /// <summary>
        /// Procura a raiz da solução durante o desenvolvimento.
        /// Não deve ser usada para localizar os JSONs publicados.
        /// </summary>
        public static string EncontrarRaizSolucao(
            string inicio)
        {
            var dir = new DirectoryInfo(inicio);

            while (dir != null)
            {
                if (File.Exists(
                        Path.Combine(
                            dir.FullName,
                            "PeriTASK.sln"
                        )))
                {
                    return dir.FullName;
                }

                dir = dir.Parent;
            }

            throw new DirectoryNotFoundException(
                "Não foi possível encontrar a raiz da solução "
                + "PeriTASK.sln."
            );
        }
    }
}