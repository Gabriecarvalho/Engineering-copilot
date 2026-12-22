# Arquitetura

## Visão geral

```text
Navegador -> Next.js -> FastAPI -> PostgreSQL + pgvector
                           |      -> armazenamento persistente de PDFs
                           |      -> embeddings locais para busca semântica
                           |      -> Ollama local para chat e análise de revisões
                           +-> BackgroundTasks -> PyMuPDF -> páginas -> chunks -> embeddings
```

- **Frontend:** Next.js apresenta projetos, documentos, revisões, chat e comparações e consome a API FastAPI.
- **API:** FastAPI expõe os endpoints de gestão, busca, RAG, histórico e comparação.
- **Serviços e repositórios:** aplicam regras de negócio e isolam consultas SQLAlchemy, incluindo busca vetorial com pgvector e filtro por projeto.
- **Armazenamento:** PDFs recebem nomes internos UUID e são persistidos fora do banco.
- **Processamento:** FastAPI `BackgroundTasks` extrai o texto por página com PyMuPDF, cria chunks sobrepostos e os indexa; extração e indexação mantêm status separados.
- **Embeddings:** `intfloat/multilingual-e5-small` é carregado de um diretório local (`EMBEDDING_MODEL_PATH`); inicialização e busca não baixam pesos automaticamente. O container instala PyTorch para CPU; Ollama executa o modelo de linguagem local.
- **RAG e comparação:** a busca recupera trechos citáveis; Ollama gera respostas e classificações, enquanto o diff textual preserva a evidência original e suas páginas.
- **Banco:** PostgreSQL mantém projetos, documentos, revisões, páginas, chunks e conversas; pgvector usa HNSW para similaridade cosseno e Alembic controla o schema.

## Decisões e limites

- O upload valida a extensão, a assinatura PDF e o tamanho durante a gravação em streaming.
- O caminho físico do arquivo não deriva do nome fornecido pelo cliente.
- Revisões são imutáveis e identificadas por documento e número de revisão.
- Exclusão de documento é lógica; arquivos e histórico permanecem disponíveis para recuperação administrativa futura.
- A tarefa de processamento roda no processo da API e não tem fila durável; se a API reiniciar, pode ser necessário reprocessar revisões que ficaram em `PENDING` ou `PROCESSING`. A API expõe retentativa de indexação, mas não recupera automaticamente tarefas de extração interrompidas.
- Os pesos do modelo não são versionados. Prepare-os explicitamente em `models/multilingual-e5-small`; se estiverem ausentes, a extração continua e a revisão pode ser indexada novamente quando os pesos estiverem disponíveis.
- Ollama é opcional no Compose; chat e análise semântica de revisões dependem do serviço e do modelo local estarem preparados.
- A aplicação não tem autenticação nem autorização por projeto. CORS não é controle de acesso; mantenha a stack em ambiente local confiável e não a exponha a redes não confiáveis.
