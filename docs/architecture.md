# Arquitetura

## Fase atual

```text
HTTP client -> FastAPI routes -> SQLAlchemy engine -> PostgreSQL 16 + pgvector
```

- **API:** FastAPI recebe requisições e expõe probes de saúde.
- **Configuração:** Pydantic Settings lê variáveis de ambiente.
- **Banco:** SQLAlchemy 2 conecta ao PostgreSQL usando Psycopg 3.
- **Migrações:** Alembic habilita a extensão pgvector; tabelas de domínio serão introduzidas com suas funcionalidades.
- **Infraestrutura:** Docker Compose mantém banco, API e volumes persistentes. Ollama é opcional pelo perfil `ai`.

## Próximos componentes

O roadmap adicionará camadas de serviços e repositórios, processamento documental, embeddings, busca vetorial, RAG, análise de revisões e interface. A inferência e os embeddings serão executados localmente, atrás de abstrações para manter provedores substituíveis.

## Decisões e limites

- Não há downloads de modelos durante a inicialização.
- O serviço Ollama não é iniciado por padrão.
- A aplicação está preparada para dados vetoriais via pgvector, mas ainda não armazena documentos ou embeddings.
- A versão atual é destinada a desenvolvimento local e ainda não possui autenticação/autorização.
