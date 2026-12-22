# Banco de dados

O serviço `db` usa PostgreSQL 16 com a imagem `pgvector/pgvector:pg16`. A migração inicial habilita a extensão `vector`; os modelos relacionais serão adicionados junto às respectivas funcionalidades.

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

Não remova o volume do banco para aplicar migrações. `docker compose down -v` remove permanentemente os dados persistidos.
