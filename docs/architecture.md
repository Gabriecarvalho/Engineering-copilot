# Arquitetura

## Fase 3

```text
HTTP client -> FastAPI routes -> services -> repositories -> PostgreSQL + pgvector
                                   |                 |                 |
                                   |                 |                 +-> chunks e vetores
                                   |                 +-> projetos, documentos, revisões e páginas
                                   +-> armazenamento PDF persistente
                                   +-> BackgroundTasks -> PyMuPDF -> chunking -> embeddings locais
HTTP client -> busca do projeto -> embedding da consulta -> distância cosseno -> trechos citáveis
```

- **API:** FastAPI fornece endpoints de projetos, documentos, revisões e busca semântica.
- **Serviços:** aplicam validação, versionamento, arquivamento, geração de embeddings e busca.
- **Repositórios:** isolam as consultas SQLAlchemy, incluindo distância cosseno com pgvector e filtro obrigatório por projeto.
- **Armazenamento:** PDFs recebem nomes internos UUID e são persistidos fora do banco.
- **Processamento:** FastAPI `BackgroundTasks` extrai o texto por página com PyMuPDF, cria chunks sobrepostos e os indexa; extração e indexação mantêm status separados.
- **Embeddings:** `intfloat/multilingual-e5-small` é carregado de um diretório local (`EMBEDDING_MODEL_PATH`); inicialização e busca não baixam pesos automaticamente.
- **Banco:** PostgreSQL mantém projetos, documentos, revisões, páginas e chunks com vetores de 384 dimensões; pgvector usa HNSW para similaridade cosseno e Alembic controla o schema.

## Decisões e limites

- O upload valida a extensão, a assinatura PDF e o tamanho durante a gravação em streaming.
- O caminho físico do arquivo não deriva do nome fornecido pelo cliente.
- Revisões são imutáveis e identificadas por documento e número de revisão.
- Exclusão de documento é lógica; arquivos e histórico permanecem disponíveis para recuperação administrativa futura.
- A tarefa de processamento roda no processo da API e não tem fila durável; se a API reiniciar, pode ser necessário reprocessar revisões que ficaram em `PENDING` ou `PROCESSING`. Um worker e uma fila persistente podem substituir esse mecanismo em uma fase posterior.
- Os pesos do modelo não são versionados. Prepare-os explicitamente em `models/multilingual-e5-small`; se estiverem ausentes, a extração continua e a revisão pode ser indexada novamente quando os pesos estiverem disponíveis.
- Não há autenticação/autorização nesta fase; mantenha a aplicação em ambiente local confiável.

RAG, comparação de revisões e interface permanecem nas próximas fases.
