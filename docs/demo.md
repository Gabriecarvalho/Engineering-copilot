# Demonstração local

Este roteiro prepara uma demonstração sintética do fluxo principal: criar um
projeto, enviar e processar PDFs, consultar respostas com fontes e comparar
revisões. Os documentos são gerados localmente e não contêm dados reais.

## Pré-requisitos

- Docker Desktop com Docker Compose v2.
- Python 3.12+ e dependências de desenvolvimento instaladas conforme o README.
- Pesos do modelo de embeddings preparados em `models/multilingual-e5-small`.
- Espaço em disco e memória para executar o modelo Ollama local.

## Preparar a stack e os modelos

Na raiz do repositório:

```powershell
Copy-Item .env.example .env
docker compose --profile ai up --build -d
docker compose exec ollama ollama pull qwen2.5:3b
```

Prepare o modelo de embeddings seguindo [models/README.md](../models/README.md).
Confirme que `http://localhost:8000/health/ready` retorna `200` e que o
frontend está disponível em `http://localhost:3000`.

## Gerar os documentos sinteticos

```powershell
python scripts/generate_demo_pdfs.py
```

O comando cria `demo-data/generated/bombeamento-rev-01.pdf` e
`demo-data/generated/bombeamento-rev-02.pdf`. Essa pasta é ignorada pelo Git.
Execute o comando novamente para recriar os mesmos conteúdos.

## Executar a demonstracao

1. No frontend, crie o projeto `Projeto demonstrativo de bombeamento`, com o
   código `NR-DEMO-PUMP` e a área `Energia`.
2. Envie `bombeamento-rev-01.pdf` como o documento
   `Especificação do sistema de bombeamento`, revisão `01`.
3. Aguarde a extracao e a indexacao terminarem. Ambas devem indicar `COMPLETED`.
4. Envie `bombeamento-rev-02.pdf` como revisão `02` do mesmo documento e aguarde
   o processamento.
5. No chat, pergunte: `Qual é a pressão de projeto na revisão atual?`. Confira as
   fontes e a revisão citada.
6. Abra a comparação das revisões `01` e `02`. O relatório deve mostrar a pressão
   alterada de `10 bar` para `12 bar` e a responsabilidade de instalação alterada
   de contratada para fornecedora.

Os resultados textuais e as páginas são deterministas. O texto produzido pelo
Ollama pode variar; valide os valores e as fontes exibidas, não a redação exata
do resumo.

## Encerrar

Use `docker compose down` para parar os serviços sem remover dados. Os documentos
gerados localmente podem ser removidos manualmente. Os volumes persistentes da
stack continuam preservados.
