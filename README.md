# Engineering Copilot

Plataforma local de inteligência documental para engenharia. O objetivo é ajudar equipes a localizar informações em documentos técnicos, responder perguntas com referências às fontes e comparar revisões sem depender de serviços pagos de IA.

> **Estado do projeto:** Fase 3 — busca semântica local em PDFs, com chunks, embeddings `multilingual-e5-small` e recuperação vetorial por projeto.

## O problema

Projetos de engenharia acumulam especificações, memoriais, relatórios e revisões. Encontrar evidências confiáveis nesses arquivos e entender o que mudou entre versões consome tempo e aumenta o risco de decisões baseadas em informações desatualizadas.

## Funcionalidades

- Gerenciar projetos, documentos e revisões.
- Enviar PDFs, manter os arquivos originais e extrair texto por página localmente.
- Buscar trechos relevantes usando embeddings e PostgreSQL/pgvector.
- Responder perguntas com citações de documento, revisão e página.
- Comparar revisões preservando as diferenças textuais originais.
- Gerar relatórios documentais.

## Arquitetura inicial

```text
Cliente HTTP
    |
    v
FastAPI (backend) ---- PostgreSQL 16 + pgvector
    |
    +---- armazenamento persistente de arquivos
    |
    +---- Ollama (perfil opcional; etapas futuras)
```

O backend usa FastAPI, SQLAlchemy, Alembic e PyMuPDF. A extração e indexação são agendadas por `BackgroundTasks` no processo da API. Seus estados são independentes e consultáveis por revisão; a busca usa embeddings locais e PostgreSQL/pgvector.

## Pré-requisitos

- Docker Desktop com Docker Compose v2.
- Git.
- Python 3.12+ (necessário para executar testes localmente; não é necessário para iniciar os containers).

## Início rápido com Docker

Na raiz do projeto, crie o arquivo de ambiente a partir do exemplo:

```powershell
Copy-Item .env.example .env
```

Altere `POSTGRES_PASSWORD` e mantenha o mesmo valor na URL de `DATABASE_URL`. O valor fornecido no exemplo é apenas para desenvolvimento local.

Inicie a API e o banco:

```bash
docker compose up --build
```

- API: <http://localhost:8000>
- Documentação interativa: <http://localhost:8000/docs>
- Liveness: <http://localhost:8000/health/live>
- Prontidão (inclui conexão com o banco): <http://localhost:8000/health/ready>
- PostgreSQL: `localhost:5432` (configurável em `.env`)

As migrações Alembic são aplicadas na inicialização do backend. Para executá-las manualmente:

```bash
docker compose exec backend alembic upgrade head
```

Para validar a configuração sem iniciar containers:

```bash
docker compose config
```

## Executar testes localmente

Crie um ambiente virtual e instale as dependências de desenvolvimento:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

Os testes usam um banco SQLite temporário e PDFs gerados durante a execução; não precisam de Docker ou de um banco PostgreSQL ativo.

## Modelos locais

O modelo de embeddings é `intfloat/multilingual-e5-small` (384 dimensões). Prepare os pesos explicitamente em `models/multilingual-e5-small` antes de indexar documentos; a API não baixa modelos ao iniciar. Consulte [models/README.md](models/README.md) para instruções.

Ollama está disponível como serviço opcional, mas ainda não é necessário para a Fase 2:

```bash
docker compose --profile ai up --build
```

Baixe um modelo explicitamente após o serviço iniciar:

```bash
docker compose exec ollama ollama pull qwen2.5:3b
```

A inferência ainda não está integrada à API nesta fase.

## Persistência e encerramento

O banco e os arquivos são mantidos em volumes Docker nomeados. Parar os containers não remove os dados:

```bash
docker compose down
```

Para remover também os dados persistidos, use `docker compose down -v` **somente se tiver certeza de que deseja apagá-los**.

### Backup e restauração do banco

Com os serviços iniciados:

```bash
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > backup.sql
```

Restaurar em um banco iniciado e vazio:

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backup.sql
```

Arquivos enviados são mantidos no volume `document_storage`. Para preservar todos os dados da aplicação, faça backup também dos volumes de arquivos e modelos.

## Endpoints disponíveis

| Método | Caminho | Uso |
|---|---|---|
| `GET` | `/health/live` | Confirma que o processo da API está ativo. |
| `GET` | `/health/ready` | Confirma que a API consegue consultar o PostgreSQL. Retorna `503` se o banco estiver indisponível. |
| `POST` | `/api/v1/projects` | Cria um projeto. |
| `GET` | `/api/v1/projects` | Lista projetos. |
| `GET`, `PATCH` | `/api/v1/projects/{project_id}` | Consulta ou atualiza um projeto. |
| `POST` | `/api/v1/projects/{project_id}/documents` | Envia um PDF e cria o documento com a primeira revisão. |
| `GET` | `/api/v1/projects/{project_id}/documents` | Lista documentos não arquivados do projeto. |
| `POST` | `/api/v1/projects/{project_id}/search` | Busca trechos semanticamente relevantes dentro do projeto. |
| `GET`, `DELETE` | `/api/v1/documents/{document_id}` | Consulta ou arquiva logicamente um documento. |
| `POST` | `/api/v1/documents/{document_id}/revisions` | Envia uma nova revisão do documento. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}` | Consulta status de processamento da revisão. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/pages` | Consulta texto extraído, por página. |
| `POST` | `/api/v1/documents/{document_id}/revisions/{revision_id}/index` | Reprocessa a indexação de uma revisão extraída. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/download` | Baixa o PDF original. |

O limite de upload padrão é 50 MiB, configurável com `MAX_UPLOAD_SIZE_MB`. Somente PDFs com assinatura válida são aceitos. PDFs protegidos por senha ou sem texto extraível (por exemplo, digitalizações sem camada OCR) ficam com status de processamento `FAILED`. A indexação tem status próprio; se o modelo não estiver preparado, a extração continua disponível e a indexação pode ser repetida após preparar o modelo. A busca requer que a revisão tenha sido extraída e indexada, limita os resultados ao projeto informado e aceita `document_id` opcional e `limit` de 1 a 20. A API responde `503` quando o modelo de embeddings não está disponível.

## Estrutura do projeto

```text
backend/
  app/
    api/v1/routes/       # Endpoints HTTP
    core/                # Configuração
    db/                  # Engine e base SQLAlchemy
    models/              # Projetos, documentos e revisões
    repositories/        # Acesso aos dados
    services/            # Regras de negócio e armazenamento
    document_processing/ # Extração por página de PDF
    workers/             # Processamento em background
  migrations/            # Migrações Alembic
  tests/                 # Testes automatizados
  requirements.txt
  requirements-dev.txt
  Dockerfile
docs/                    # Arquitetura, banco, API e desenvolvimento
infrastructure/docker/   # Recursos de infraestrutura adicionais
models/                  # Instruções para modelos locais
storage/                 # Área de dados persistentes (não versionada)
docker-compose.yml
```

## Roadmap

1. **Fundação:** API, PostgreSQL/pgvector, migrações, Docker Compose e CI básico.
2. **Documentos:** projetos, upload, versões e extração de PDF. (Em implementação no PR da Fase 2.)
3. **Busca:** chunking, multilingual-e5-small e busca vetorial. (Em implementação.)
4. **Assistente:** RAG local, referências e histórico.
5. **Comparação:** diferenças textuais e análise de alterações.
6. **Interface:** dashboard, documentos, chat e comparação.
7. **Finalização:** ampliar CI, executar testes de integração, finalizar documentação e preparar a demonstração.

## GitHub e contribuição

Use Issues para acompanhar tarefas, branches `feature/*`, `fix/*`, `refactor/*` ou `docs/*` criadas a partir de `develop`, commits Conventional Commits e Pull Requests para integração. Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para o fluxo e o checklist.

## Segurança e limitações

Esta versão é uma base de desenvolvimento local, não uma implantação de produção. Ainda não há autenticação ou autorização por projeto. O processamento em background usa tarefas em memória do processo da API, então uma reinicialização pode interromper tarefas em andamento. Não exponha os serviços publicamente nem use documentos confidenciais até que os controles de segurança previstos estejam implementados.

## Licença

Ainda não definida.
