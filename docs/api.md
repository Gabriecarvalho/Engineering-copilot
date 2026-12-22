# API

## Base URL

`http://localhost:8000`

## Health

### `GET /health/live`

Liveness probe; confirms that the FastAPI process is responding. It does not depend on PostgreSQL.

Successful response (`200`):

```json
{"status": "ok"}
```

### `GET /health/ready`

Readiness probe; executes `SELECT 1` against PostgreSQL.

Successful response (`200`):

```json
{"status": "ok", "database": "ok"}
```

Unavailable database response (`503`):

```json
{"detail": "database_unavailable"}
```

Project, document, chat, and comparison endpoints will be added in later roadmap phases.
