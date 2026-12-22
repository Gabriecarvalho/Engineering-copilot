# Modelos locais

Os pesos dos modelos não são versionados neste repositório e não são baixados ao iniciar os containers.

O modelo de embeddings planejado é `intfloat/multilingual-e5-small`, com vetores de dimensão 384. Na fase de embeddings, os arquivos serão preparados explicitamente e montados no volume `local_models` para permitir execução offline após a preparação.

O serviço Ollama é opcional (`docker compose --profile ai up`) e também mantém os pesos em um volume Docker. Nesta fase ele não está conectado a nenhuma funcionalidade da API.
