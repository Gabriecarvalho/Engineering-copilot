# Banco de dados

O serviço `db` usa PostgreSQL 16 com a imagem `pgvector/pgvector:pg16`. A extensão `vector` é habilitada pela migração inicial.

## Entidades implementadas

- **projects:** código único, nome, descrição, área e datas de criação/atualização.
- **documents:** projeto, nome, categoria, descrição e exclusão lógica.
- **document_revisions:** número da revisão, caminho do arquivo, SHA-256, nome original, MIME type, estado e erro de processamento.
- **document_pages:** texto extraído, indexado pelo número da página dentro da revisão.
- **document_chunks:** trecho de texto com página, índice, offsets de caracteres e embedding `vector(384)`, vinculado a uma revisão.

Os IDs são UUID. Os documentos têm chave estrangeira para o projeto. Números de revisão são únicos dentro do mesmo documento, e cada página aparece uma vez por revisão. As revisões mantêm o arquivo original fora do banco de dados.

Extração (`processing_status`) e indexação (`indexing_status`) têm estado e erro próprios. Chunks são únicos por revisão e posição; um índice HNSW PostgreSQL com `vector_cosine_ops` acelera a busca por cosseno. A consulta também filtra por projeto, documento ativo e revisão com ambos os estados `COMPLETED`.

## Configuração

`DATABASE_URL` usa o formato SQLAlchemy/Psycopg:

```text
postgresql+psycopg://<usuario>:<senha>@<host>:5432/<banco>
```

Dentro da rede Docker, o host do banco é `db`. O volume `postgres_data` persiste os dados entre reinicializações.

## Migrações

O backend aguarda o healthcheck do PostgreSQL e executa `alembic upgrade head` antes de iniciar. Para consultar a revisão atual:

```bash
docker compose exec backend alembic current
```

As migrações criam as tabelas de projetos, documentos, revisões, páginas e chunks, além da extensão pgvector e do índice vetorial. Não remova o volume do banco para aplicá-las. `docker compose down -v` remove permanentemente os dados persistidos.
