# Modelos locais

Os pesos dos modelos não são versionados neste repositório e não são baixados ao iniciar os containers. Prepare o modelo de embeddings explicitamente na raiz do repositório:

```powershell
python -m pip install -r backend/requirements.txt
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small').save('models/multilingual-e5-small')"
```

O diretório `models/multilingual-e5-small` deve conter todos os arquivos do modelo `intfloat/multilingual-e5-small`, que gera vetores de 384 dimensões. O Docker monta `./models` como somente leitura em `/app/models`; por padrão, a API espera os pesos em `/app/models/multilingual-e5-small`. Para alterar esse caminho, configure `EMBEDDING_MODEL_PATH` no `.env`.

A preparação acima exige acesso à internet e é feita uma única vez. Depois disso, a API carrega os pesos locais sem downloads automáticos. Se os arquivos não estiverem disponíveis ou não puderem ser carregados, a extração do PDF ainda será concluída, a indexação ficará `FAILED` e a API poderá repetir a indexação quando o modelo estiver preparado.

O serviço Ollama continua opcional (`docker compose --profile ai up`), armazena seus próprios pesos em volume Docker e não é utilizado pela busca semântica desta fase.
