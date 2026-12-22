# Desenvolvimento local

## API e banco em containers

1. Copie `.env.example` para `.env` e ajuste as credenciais locais.
2. Inicie o frontend, banco e API com `docker compose up --build`.
3. Acesse `http://localhost:3000` para usar a interface, `/docs` para explorar a API ou `/health/ready` para conferir a conexão com o banco.
4. Configure `MAX_UPLOAD_SIZE_MB` se precisar alterar o limite de upload (padrão: 50 MiB).
5. Para indexar e buscar documentos, prepare os pesos locais conforme [models/README.md](../models/README.md). O caminho padrão dentro do container é `/app/models/multilingual-e5-small`.

Os PDFs originais são gravados no volume persistente `document_storage`. O processamento atual usa `BackgroundTasks`; não é necessária outra fila para executar o MVP.

O frontend é publicado em `http://localhost:3000` e consome a API por
`NEXT_PUBLIC_API_BASE_URL` (padrão `http://localhost:8000`). Essa URL é incorporada
no build do frontend. `CORS_ORIGINS` configura as origens web permitidas pela API
e aceita uma lista separada por vírgulas. A configuração CORS não fornece
autenticação ou autorização.

Para executar o frontend sem Docker:

```powershell
Set-Location frontend
npm ci
$env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:8000"
npm run dev
```

Com o backend em execução, abra `http://localhost:3000`.

## Testes

Com Python 3.12+:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
python -m pytest
```

Os testes de API usam SQLite em memória, storage temporário e PDFs gerados durante a execução. Não precisam de Docker nem de PostgreSQL ativo.

## Validar o frontend

Com Node.js 22+:

```powershell
Set-Location frontend
npm ci
npm run lint
npm test
npx tsc --noEmit
npm run build
```

O workflow do GitHub Actions executa essas verificações junto com os testes do
backend, a validação do Compose e das migrações. Para testar o fluxo demonstrável
com PDFs sintéticos e Ollama local, siga [demo.md](demo.md).

## Operação do Compose

- Validar a configuração: `docker compose config`
- Iniciar: `docker compose up --build`
- Iniciar somente frontend: `docker compose up --build frontend`
- Iniciar também Ollama: `docker compose --profile ai up --build`
- Parar mantendo dados: `docker compose down`
- Apagar containers e volumes: `docker compose down -v` (irreversível para os dados armazenados)
