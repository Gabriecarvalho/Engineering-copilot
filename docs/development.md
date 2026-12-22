# Desenvolvimento local

## API e banco em containers

1. Copie `.env.example` para `.env` e ajuste as credenciais locais.
2. Inicie o banco e a API com `docker compose up --build`.
3. Acesse `/docs` para explorar a API ou `/health/ready` para conferir a conexão com o banco.
4. Configure `MAX_UPLOAD_SIZE_MB` se precisar alterar o limite de upload (padrão: 50 MiB).
5. Para indexar e buscar documentos, prepare os pesos locais conforme [models/README.md](../models/README.md). O caminho padrão dentro do container é `/app/models/multilingual-e5-small`.

Os PDFs originais são gravados no volume persistente `document_storage`. O processamento atual usa `BackgroundTasks`; não é necessária outra fila para executar o MVP.

## Testes

Com Python 3.12+:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
python -m pytest
```

Os testes de API usam SQLite em memória, storage temporário e PDFs gerados durante a execução. Não precisam de Docker nem de PostgreSQL ativo.

## Operação do Compose

- Validar a configuração: `docker compose config`
- Iniciar: `docker compose up --build`
- Iniciar também Ollama: `docker compose --profile ai up --build`
- Parar mantendo dados: `docker compose down`
- Apagar containers e volumes: `docker compose down -v` (irreversível para os dados armazenados)
