# Engineering Copilot frontend

Interface web local do Engineering Copilot. O frontend usa Next.js, React,
TypeScript e Tailwind CSS e consome somente a API FastAPI existente.

## Executar localmente

Requisitos: Node.js 22+ e API em execução.

```powershell
npm ci
$env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:8000"
npm run dev
```

Abra <http://localhost:3000>. Para outro endereço da API, configure
`NEXT_PUBLIC_API_BASE_URL` antes de iniciar ou gerar o build. A API precisa
permitir a origem web em `CORS_ORIGINS`.

## Validar

```powershell
npm run lint
npx tsc --noEmit
npm run build
```

## Docker Compose

Na raiz do repositório, execute `docker compose up --build`; a interface estará
disponível em <http://localhost:3000>. A URL da API é incorporada ao bundle na
etapa de build. Consulte o README da raiz para configuração, inicialização dos
serviços e limitações de segurança.

## Segurança

A API atual não oferece autenticação ou autorização. Use somente no ambiente
local e não exponha a interface ou a API a redes não confiáveis nem a documentos
confidenciais.
