# Desenvolvimento local

## API e banco em containers

1. Copie `.env.example` para `.env` e ajuste as credenciais locais.
2. Inicie o banco e a API com `docker compose up --build`.
3. Acesse `/docs` para explorar a API ou `/health/ready` para conferir a conexão com o banco.

## Testes

Com Python 3.12+:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

Os testes unitários de saúde simulam os estados do banco e não necessitam de Docker.

## Operação do Compose

- Validar a configuração: `docker compose config`
- Iniciar: `docker compose up --build`
- Iniciar também Ollama: `docker compose --profile ai up --build`
- Parar mantendo dados: `docker compose down`
- Apagar containers e volumes: `docker compose down -v` (irreversível para os dados armazenados)
