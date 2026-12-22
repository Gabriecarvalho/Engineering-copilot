# Arquitetura

## Fase 2

```text
HTTP client -> FastAPI routes -> services -> repositories -> PostgreSQL
                                   |                 |
                                   |                 +-> metadados e texto por página
                                   +-> armazenamento PDF persistente
                                   +-> BackgroundTasks -> extração PyMuPDF
```

- **API:** FastAPI fornece endpoints de projetos, documentos e revisões.
- **Serviços:** aplicam validação, versionamento, arquivamento e fluxo de processamento.
- **Repositórios:** isolam as consultas SQLAlchemy.
- **Armazenamento:** PDFs recebem nomes internos UUID e são persistidos fora do banco.
- **Processamento:** FastAPI `BackgroundTasks` extrai o texto de cada página com PyMuPDF e atualiza o status da revisão.
- **Banco:** PostgreSQL mantém projetos, documentos, revisões e páginas extraídas; Alembic controla o schema.

## Decisões e limites

- O upload valida a extensão, a assinatura PDF e o tamanho durante a gravação em streaming.
- O caminho físico do arquivo não deriva do nome fornecido pelo cliente.
- Revisões são imutáveis e identificadas por documento e número de revisão.
- Exclusão de documento é lógica; arquivos e histórico permanecem disponíveis para recuperação administrativa futura.
- A tarefa de processamento roda no processo da API e não tem fila durável; se a API reiniciar, pode ser necessário reprocessar revisões que ficaram em `PENDING` ou `PROCESSING`. Um worker e uma fila persistente podem substituir esse mecanismo em uma fase posterior.
- Não há autenticação/autorização nesta fase; mantenha a aplicação em ambiente local confiável.

Embeddings, busca vetorial, RAG, comparação e interface permanecem nas próximas fases.
