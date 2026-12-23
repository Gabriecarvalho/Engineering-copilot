# Engineering Copilot

Plataforma local de inteligência documental para engenharia. O objetivo é ajudar equipes a localizar informações em documentos técnicos, responder perguntas com referências às fontes e comparar revisões sem depender de serviços pagos de IA.

> **Estado do projeto:** Fase 7 — finalização do MVP local: ampliar a CI, validar os fluxos integrados e preparar uma demonstração reproduzível. Consulte a [Issue #13](https://github.com/Gabriecarvalho/Engineering-copilot/issues/13).

## O problema

Projetos de engenharia acumulam especificações, memoriais, relatórios e revisões. Encontrar evidências confiáveis nesses arquivos e entender o que mudou entre versões consome tempo e aumenta o risco de decisões baseadas em informações desatualizadas.

## Funcionalidades

- Gerenciar projetos, documentos e revisões.
- Enviar PDFs, manter os arquivos originais e extrair texto por página localmente.
- Buscar trechos relevantes usando embeddings e PostgreSQL/pgvector.
- Responder perguntas com RAG local e citações de documento, revisão e página.
- Persistir o histórico de conversas por projeto.
- Comparar revisões preservando diferenças textuais exatas e páginas de origem.
- Classificar e resumir alterações com o modelo local Ollama.
- Acompanhar projetos e processamento documental em um dashboard responsivo.
- Consultar documentos pelo chat e visualizar as fontes citadas por página e revisão.
- Comparar revisões diretamente pela interface.

## Arquitetura

```text
Navegador -> Next.js (frontend) -> FastAPI (backend) -> PostgreSQL 16 + pgvector
                                      |               -> armazenamento persistente
                                      +--------------- Ollama (perfil opcional)
```

O frontend Next.js consome exclusivamente a API FastAPI. O backend usa SQLAlchemy, Alembic e PyMuPDF. A extração e indexação são agendadas por `BackgroundTasks` no processo da API. Seus estados são independentes e consultáveis por revisão; a busca usa embeddings locais e PostgreSQL/pgvector.

## Pré-requisitos

- Docker Desktop com Docker Compose v2.
- Git.
- Node.js 22+ e npm (somente para executar ou validar o frontend fora do Docker).
- Python 3.12+ (necessário para executar testes localmente; não é necessário para iniciar os containers).

## Início rápido com Docker

Os comandos abaixo são para Windows PowerShell e devem ser executados na raiz do
repositório. Na primeira execução, você precisa preparar os embeddings e baixar o
modelo de linguagem do Ollama. Requer Docker Desktop com Compose v2 e Python 3.12.

### 1. Configurar o ambiente

Se ainda não existir, crie `.env` a partir do exemplo:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Se alterar `POSTGRES_PASSWORD`, use a mesma senha em `DATABASE_URL`. A senha do
exemplo é apenas para desenvolvimento local.

### 2. Baixar o modelo de embeddings (uma vez)

O modelo `intfloat/multilingual-e5-small` é usado para indexar documentos e fazer
buscas semânticas. Os pesos não estão incluídos no repositório nem são baixados
automaticamente. Ainda na raiz, execute:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small').save('models/multilingual-e5-small')"
deactivate
```

Esse download exige internet. Depois de preparado, os pesos ficam em
`models/multilingual-e5-small` e são montados no container da API.

### 3. Iniciar frontend, API, banco e Ollama

```powershell
docker compose --profile ai up --build -d
```

O comando constrói as imagens e inicia a stack em segundo plano. Aguarde a API
ficar pronta antes de baixar o modelo de linguagem.

### 4. Baixar o modelo de linguagem do Ollama (uma vez)

```powershell
docker compose exec ollama ollama pull qwen2.5:3b
```

O arquivo do modelo fica no volume Docker `ollama_data`, então não precisa ser
baixado de novo nas próximas inicializações, desde que o volume não seja removido.

### 5. Acessar e verificar

- Frontend: <http://localhost:3000>
- API: <http://localhost:8000>
- Documentação interativa: <http://localhost:8000/docs>
- Liveness: <http://localhost:8000/health/live>
- Prontidão (inclui conexão com o banco): <http://localhost:8000/health/ready>
- PostgreSQL: `localhost:5432` (configurável em `.env`)

Para ver o estado dos containers e acompanhar os logs:

```powershell
docker compose ps
docker compose logs -f
```

Nas próximas vezes, com os dois modelos já preparados, inicie os serviços sem
reconstruir as imagens:

```powershell
docker compose --profile ai up -d
```

Se não precisar do chat com Ollama, inicie apenas frontend, API e banco com
`docker compose up --build -d`. Nesse modo, a API não consegue gerar respostas
com o modelo de linguagem; perguntas que precisem dele retornam serviço indisponível.

O frontend se conecta à API em `NEXT_PUBLIC_API_BASE_URL`. Como essa variável é
incorporada durante o build, atualize-a antes de reconstruir o container quando a
API não estiver em `http://localhost:8000`. Configure as origens permitidas pelo
CORS em `CORS_ORIGINS` (separadas por vírgula). CORS permite a comunicação do
navegador, mas **não substitui autenticação ou autorização**.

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

O Sentence Transformers (`intfloat/multilingual-e5-small`, 384 dimensões) gera os
embeddings para indexação e busca semântica. Ollama executa o modelo de linguagem
local `qwen2.5:3b` para respostas do chat e análise das revisões. São componentes
diferentes; para usar o fluxo completo, prepare ambos seguindo as etapas acima.
Instruções detalhadas para embeddings estão em [models/README.md](models/README.md).
Os dois modelos ficam armazenados localmente: os embeddings no diretório `models/`
e o modelo do Ollama no volume `ollama_data`. Nenhum provedor hospedado externo é
integrado.

## Demonstração

O roteiro de [demonstração local](docs/demo.md) prepara a stack, gera PDFs
sintéticos e percorre upload, processamento, chat com fontes e comparação de
revisões. Os documentos gerados ficam em `demo-data/generated/` e não são
versionados.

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
| `POST` | `/api/v1/projects/{project_id}/questions` | Responde uma pergunta com contexto recuperado, fontes e histórico opcional. |
| `GET` | `/api/v1/projects/{project_id}/conversations` | Lista conversas do projeto. |
| `GET` | `/api/v1/projects/{project_id}/conversations/{conversation_id}` | Consulta mensagens e citações de uma conversa do projeto. |
| `POST` | `/api/v1/projects/{project_id}/documents/{document_id}/comparisons` | Compara duas revisões processadas e retorna relatório com alterações e páginas. |
| `GET`, `DELETE` | `/api/v1/documents/{document_id}` | Consulta ou arquiva logicamente um documento. |
| `POST` | `/api/v1/documents/{document_id}/revisions` | Envia uma nova revisão do documento. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}` | Consulta status de processamento da revisão. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/pages` | Consulta texto extraído, por página. |
| `POST` | `/api/v1/documents/{document_id}/revisions/{revision_id}/index` | Reprocessa a indexação de uma revisão extraída. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/download` | Baixa o PDF original. |

O limite de upload padrão é 50 MiB, configurável com `MAX_UPLOAD_SIZE_MB`. Somente PDFs com assinatura válida são aceitos. PDFs protegidos por senha ou sem texto extraível (por exemplo, digitalizações sem camada OCR) ficam com status de processamento `FAILED`. A indexação tem status próprio; se o modelo não estiver preparado, a extração continua disponível e a indexação pode ser repetida após preparar o modelo. A busca requer que a revisão tenha sido extraída e indexada, limita os resultados ao projeto informado e aceita `document_id`, `revision_id` e `limit` de 1 a 20.

Para fazer uma pergunta, envie `{"question":"Qual é a pressão nominal?","document_id":"<uuid-opcional>","revision_id":"<uuid-opcional>","conversation_id":"<uuid-opcional>"}` ao endpoint de perguntas. A resposta inclui o ID da conversa, o conteúdo da resposta e fontes identificadas como `[S1]`, com documento, revisão, página e trecho. Sem evidências recuperadas, a API retorna uma resposta explícita de insuficiência documental sem consultar o modelo. Conversas e mensagens são persistidas no banco e limitadas ao projeto da rota. O Ollama indisponível resulta em `503`; resposta inválida do modelo ou citação inexistente resulta em `502`.

Para comparar revisões do mesmo documento, envie `old_revision_id` e `new_revision_id` ao endpoint de comparações. As duas revisões precisam ter sido processadas. O relatório identifica adições, remoções e modificações por diff textual determinístico, preserva os trechos anteriores/atuais e suas páginas, e acrescenta categoria e resumo semântico do modelo local. A análise do LLM contextualiza as diferenças, mas nunca substitui o texto extraído como evidência. Revisões de outro documento/projeto são rejeitadas; falhas do Ollama retornam erro explícito.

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
frontend/
  src/app/               # Dashboard, projetos, documentos, chat e comparação
  src/components/        # Navegação, formulários e estados de processamento
  src/lib/               # Cliente HTTP e tipos compartilhados da interface
  Dockerfile
docs/                    # Arquitetura, banco, API e desenvolvimento
infrastructure/docker/   # Recursos de infraestrutura adicionais
models/                  # Instruções para modelos locais
storage/                 # Área de dados persistentes (não versionada)
docker-compose.yml
```

## Roadmap

1. **Fundação:** API, PostgreSQL/pgvector, migrações, Docker Compose e CI básico.
2. **Documentos:** projetos, upload, versões e extração de PDF.
3. **Busca:** chunking, multilingual-e5-small e busca vetorial.
4. **Assistente:** RAG local, referências e histórico.
5. **Comparação:** diferenças textuais e análise de alterações.
6. **Interface:** dashboard, documentos, chat e comparação.
7. **Finalização (em andamento):** ampliar CI, validar fluxos integrados,
   finalizar documentação e preparar a demonstração.

## GitHub e contribuição

Use Issues para acompanhar tarefas, branches `feature/*`, `fix/*`, `refactor/*` ou `docs/*` criadas a partir de `develop`, commits Conventional Commits e Pull Requests para integração. Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para o fluxo e o checklist.

## Segurança e limitações

Esta versão é uma base de desenvolvimento local, não uma implantação de produção. Ainda não há autenticação ou autorização por projeto. O processamento em background usa tarefas em memória do processo da API, então uma reinicialização pode interromper tarefas em andamento. Não exponha os serviços publicamente nem use documentos confidenciais até que os controles de segurança previstos estejam implementados.

## Licença

Ainda não definida.
