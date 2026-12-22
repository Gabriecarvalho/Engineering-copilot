# API

## Endereço base

`http://localhost:8000`

A documentação interativa do OpenAPI fica disponível em `/docs`.

O CORS aceita por padrão as origens locais `http://localhost:3000` e
`http://127.0.0.1:3000`. Configure outras origens com `CORS_ORIGINS`, como uma
lista separada por vírgulas. Essa configuração habilita chamadas do navegador e
não substitui autenticação nem autorização.

## Saúde

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/health/live` | Confirma que o processo da API está respondendo. |
| `GET` | `/health/ready` | Verifica a conexão com PostgreSQL; retorna `503` se estiver indisponível. |

## Projetos

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/api/v1/projects` | Cria um projeto. |
| `GET` | `/api/v1/projects?offset=0&limit=50` | Lista projetos. `limit` deve estar entre 1 e 100. |
| `GET` | `/api/v1/projects/{project_id}` | Consulta os dados de um projeto. |
| `PATCH` | `/api/v1/projects/{project_id}` | Atualiza nome, descrição ou área do projeto. |

Exemplo de criação:

```json
{
  "name": "Projeto Piloto",
  "code": "NR-PILOTO",
  "description": "Projeto de demonstração",
  "area": "Energia"
}
```

O código do projeto é removido de espaços nas extremidades e normalizado para maiúsculas.

## Documentos e revisões

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/api/v1/projects/{project_id}/documents` | Envia um PDF e cria o documento com a primeira revisão. |
| `GET` | `/api/v1/projects/{project_id}/documents?offset=0&limit=50` | Lista documentos ativos do projeto. |
| `GET` | `/api/v1/documents/{document_id}` | Consulta metadados e status das revisões. |
| `DELETE` | `/api/v1/documents/{document_id}` | Arquiva o documento; histórico e arquivos são mantidos. |
| `POST` | `/api/v1/documents/{document_id}/revisions` | Envia outra revisão do documento. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}` | Consulta os dados e o status de processamento da revisão. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/pages` | Consulta o texto extraído por página após o processamento. |
| `POST` | `/api/v1/documents/{document_id}/revisions/{revision_id}/index` | Reprocessa os chunks e embeddings de uma revisão extraída. |
| `GET` | `/api/v1/documents/{document_id}/revisions/{revision_id}/download` | Baixa o PDF original. |
| `POST` | `/api/v1/projects/{project_id}/search` | Busca semanticamente nos documentos indexados do projeto. |

O envio utiliza `multipart/form-data`. O primeiro envio aceita:

- `file` (PDF obrigatório).
- `revision_number` (padrão: `1`).
- `name` (opcional; padrão: nome do arquivo sem extensão).
- `description` (opcional).
- `document_type` (padrão: `technical`).

O envio de revisões seguintes aceita `file` e `revision_number`, que deve ser único dentro do documento. Os endpoints de upload retornam `202 Accepted` com o documento e a revisão. Consulte o endpoint da revisão até o status ser `COMPLETED` ou `FAILED`.

Extração e indexação têm status independentes (`PENDING`, `PROCESSING`, `COMPLETED` e `FAILED`), consultáveis no endpoint da revisão. Uma falha de embeddings não remove o texto extraído; depois de preparar os pesos, use o endpoint `/index` para repetir a indexação. O retry retorna `409` enquanto outra indexação estiver pendente ou em andamento.

### Busca semântica

Envie uma pergunta e, opcionalmente, limite a busca a um documento. A busca sempre exige o projeto e não retorna documentos arquivados nem revisões sem extração e indexação concluídas.

```json
{
  "query": "Qual é a pressão nominal especificada?",
  "document_id": null,
  "revision_id": null,
  "limit": 5
}
```

`document_id` e `revision_id` são filtros opcionais. O limite de resultados varia
de 1 a 20. Cada resultado inclui o documento, revisão, página, trecho e
similaridade. A busca retorna `404` se o projeto não existir e `503` se o modelo
de embeddings não estiver disponível ou falhar ao gerar vetores.

### Assistente documental

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/api/v1/projects/{project_id}/questions` | Responde uma pergunta com trechos recuperados e citações. |
| `GET` | `/api/v1/projects/{project_id}/conversations?offset=0&limit=20` | Lista conversas do projeto. |
| `GET` | `/api/v1/projects/{project_id}/conversations/{conversation_id}` | Consulta mensagens e fontes de uma conversa. |

O corpo de `POST /questions` aceita `question` e, opcionalmente,
`document_id`, `revision_id` e `conversation_id`. Os filtros limitam a busca ao
documento ou à revisão indicados; `conversation_id` continua limitado ao
projeto da rota.

```json
{
  "question": "Qual é a pressão de projeto?",
  "document_id": null,
  "revision_id": null,
  "conversation_id": null
}
```

A resposta inclui `answer`, `conversation_id`, `message_id` e `sources`. Cada
fonte contém o identificador `[S1]`, documento, revisão, página e trecho
recuperado. Sem evidências, a API informa que não encontrou conteúdo suficiente
e não chama o modelo. Ollama indisponível retorna `503`; resposta inválida ou
citação inexistente retorna `502`.

### Comparação de revisões

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/api/v1/projects/{project_id}/documents/{document_id}/comparisons` | Compara duas revisões processadas do mesmo documento. |

Envie `old_revision_id` e `new_revision_id`. A resposta contém as revisões
comparadas, um resumo e as alterações com tipo, categoria, trechos e páginas de
origem. O diff textual é determinístico; Ollama classifica e resume as mudanças,
sem substituir o texto extraído como evidência. Revisões iguais ou ainda não
processadas são rejeitadas; recursos fora do projeto retornam `404`.

São aceitos apenas arquivos com extensão `.pdf` e assinatura de PDF válida. `MAX_UPLOAD_SIZE_MB` tem padrão de 50 MiB. PDFs protegidos por senha ou sem texto extraível (por exemplo, digitalizações sem OCR) ficam com status `FAILED`; OCR não está implementado.

Erros esperados incluem `404` para recursos inexistentes, `409` para número de revisão duplicado, retry em andamento ou páginas solicitadas antes do processamento, `413` para arquivos acima do limite, `415` para arquivo inválido ou tipo não suportado e `503` para indisponibilidade do modelo de embeddings.

## Limitações atuais

Autenticação e autorização por projeto ainda não estão implementadas. Mantenha esta API local e não a exponha a redes não confiáveis.
