# Contribuindo

## Fluxo de trabalho

1. Abra ou escolha uma Issue para a tarefa.
2. Crie uma branch a partir de `develop`:
   - `feature/<nome>`
   - `fix/<nome>`
   - `refactor/<nome>`
   - `docs/<nome>`
3. Faça commits pequenos usando Conventional Commits:
   - `feat(api): add readiness endpoint`
   - `fix(db): handle unavailable database`
   - `test(api): cover health endpoints`
   - `docs(readme): explain local setup`
4. Abra um Pull Request para `develop`, relacionando a Issue.
5. Descreva contexto, objetivo, implementação, testes e impactos.
6. Aguarde as verificações e a revisão antes de integrar.

Não faça commits diretamente em `main`. Promova para `main` somente versões estáveis.
No GitHub, `main` exige Pull Request, a verificação `Backend tests and Compose validation` e não permite force-push. Ajuste a quantidade de aprovações exigida quando houver outros colaboradores.

## Padrão de merge

Integre Pull Requests usando **Squash and merge**. O título do commit resultante deve seguir Conventional Commits (`<type>(<scope>): <description>`), por exemplo:

```text
chore(infra): establish local Engineering Copilot foundation
```

Assim, cada Pull Request gera um commit consolidado, com uma mensagem consistente com o histórico do projeto.

## Antes de abrir o Pull Request

- Execute `python -m pytest`.
- Se a alteração envolver containers, valide com `docker compose config` e, quando possível, `docker compose up --build`.
- Atualize a documentação e os testes relacionados.
- Não inclua `.env`, credenciais, documentos privados ou modelos grandes.
