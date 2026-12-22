# Engineering Copilot
## Especificação Técnica, Arquitetura e Organização do Projeto

**Projeto:** Engineering Copilot  
**Tipo:** Plataforma de inteligência documental para engenharia  
**Objetivo:** Desenvolver uma plataforma capaz de processar documentos técnicos, responder perguntas com base em seu conteúdo, comparar revisões de documentos e apresentar respostas fundamentadas em referências aos arquivos originais.

---

# 1. Visão Geral do Projeto

O Engineering Copilot será uma plataforma de inteligência documental voltada para empresas de engenharia e gestão de projetos.

Empresas que trabalham com engenharia lidam diariamente com grandes volumes de documentos, como:

- Especificações técnicas.
- Memoriais descritivos.
- Relatórios de engenharia.
- Documentos de fornecedores.
- Normas técnicas.
- Planilhas.
- Documentações de projetos.
- Revisões de documentos técnicos.

Encontrar informações específicas nesses arquivos, identificar alterações entre revisões e garantir que as informações utilizadas estejam corretas pode consumir muito tempo dos profissionais.

O Engineering Copilot busca solucionar esse problema por meio de uma plataforma que utiliza processamento de documentos, embeddings, busca vetorial e modelos de linguagem executados localmente.

## 1.1 Objetivos principais

A aplicação deverá oferecer três funcionalidades centrais:

1. **Inteligência documental:** permitir que usuários façam perguntas sobre documentos e recebam respostas contextualizadas, com referências às fontes utilizadas.
2. **Comparação de revisões:** identificar alterações entre diferentes versões de um documento técnico, destacando informações adicionadas, removidas ou modificadas.
3. **Assistente inteligente:** disponibilizar uma interface conversacional capaz de consultar documentos, recuperar informações e auxiliar profissionais na análise documental.

## 1.2 Princípios do projeto

- Toda a infraestrutura deverá funcionar localmente.
- Não depender de APIs externas pagas para processamento, embeddings ou inferência de IA.
- Priorizar modularidade e separação de responsabilidades.
- Utilizar PostgreSQL como banco de dados relacional e vetorial.
- Garantir rastreabilidade das respostas geradas.
- Não permitir que o modelo invente informações ausentes nos documentos.
- Manter separação entre documentos, projetos e usuários.
- Desenvolver uma arquitetura preparada para futuras expansões.

---

# 2. Stack Tecnológica

## 2.1 Backend

**FastAPI + Python**

Responsável por toda a lógica de negócio, processamento documental, integração com os modelos de IA e disponibilização das APIs.

Tecnologias:

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- Uvicorn
- PyMuPDF para extração de conteúdo de PDFs.
- python-docx para documentos DOCX.
- Pandas e OpenPyXL para processamento de planilhas, conforme necessidade.

## 2.2 Banco de dados

**PostgreSQL + pgvector**

Um único PostgreSQL será utilizado para armazenar tanto os dados relacionais quanto os vetores.

Extensões e recursos:

- PostgreSQL 16+
- pgvector
- JSONB para metadados.
- Índices vetoriais para recuperação semântica.
- Índices tradicionais para consultas relacionais.

O pgvector deverá armazenar os embeddings dos trechos extraídos dos documentos, permitindo realizar pesquisas por similaridade semântica.

Não utilizar um banco vetorial externo neste primeiro momento.

## 2.3 Modelo de embeddings

**intfloat/multilingual-e5-small**

Utilizar o modelo multilingual-e5-small por meio da biblioteca Sentence Transformers.

Requisitos:

- Executar localmente.
- Não depender de serviços externos durante a geração dos embeddings.
- Suportar documentos em português e inglês.
- Padronizar a geração de embeddings para documentos e consultas.
- Armazenar os vetores no PostgreSQL utilizando pgvector.

Dimensão esperada: 384.

Importante: respeitar o formato de entrada do modelo:

- Documentos: utilizar o prefixo `passage:`.
- Consultas: utilizar o prefixo `query:`.

Implementar uma camada de abstração para o serviço de embeddings, evitando acoplamento direto do restante da aplicação à biblioteca Sentence Transformers.

O modelo deverá ser baixado previamente e disponibilizado localmente para execução offline.

## 2.4 Modelo de linguagem (LLM)

A arquitetura deverá permitir executar modelos de linguagem localmente.

Sugestão inicial: utilizar Ollama como servidor local de inferência.

O Ollama poderá executar modelos compatíveis com o hardware disponível.

Responsabilidades:

- Gerar respostas a partir dos trechos recuperados.
- Resumir documentos.
- Comparar revisões.
- Identificar alterações relevantes.
- Produzir respostas estruturadas.
- Gerar relatórios.

A comunicação com o modelo deverá ocorrer por meio de uma camada de abstração, permitindo substituir o provedor local futuramente sem modificar as regras de negócio.

Não tornar o Ollama uma dependência espalhada pelo código. Criar uma interface de serviço de LLM.

**Importante:** Ollama será apenas o mecanismo de execução do modelo. A aplicação não deverá depender de serviços hospedados externamente.

## 2.5 Infraestrutura

- Docker
- Docker Compose
- PostgreSQL com pgvector
- FastAPI
- Ollama
- Volumes persistentes
- Rede interna Docker

## 2.6 Frontend

Caso o frontend seja desenvolvido neste projeto:

- Next.js
- React
- TypeScript
- Tailwind CSS
- Recharts, caso sejam necessários gráficos.

O frontend deverá consumir exclusivamente a API do FastAPI.

Manter o frontend desacoplado do backend.

---

# 3. Arquitetura da Aplicação

A aplicação deverá seguir uma arquitetura modular, organizada por responsabilidades e preparada para crescimento.

## 3.1 Componentes principais

1. API Layer: recebe e valida requisições HTTP.
2. Service Layer: concentra as regras de negócio.
3. Repository Layer: responsável pela comunicação com o banco de dados.
4. Document Processing: responsável pela extração e preparação dos documentos.
5. Embedding Service: geração de embeddings.
6. Vector Search: recuperação semântica de informações.
7. RAG Service: coordena recuperação de contexto e geração de respostas.
8. LLM Service: comunicação com o modelo local.
9. Revision Analysis: comparação entre revisões.
10. Storage Service: gerenciamento dos arquivos originais.

## 3.2 Fluxo de processamento documental

Quando um usuário realizar upload de um documento, o sistema deverá executar o seguinte fluxo:

1. Receber o arquivo.
2. Validar extensão, tamanho e integridade.
3. Associar o documento a um projeto.
4. Armazenar o arquivo original.
5. Extrair o conteúdo textual.
6. Identificar páginas, seções e metadados.
7. Dividir o conteúdo em chunks.
8. Gerar embeddings utilizando multilingual-e5-small.
9. Armazenar os chunks e seus embeddings no PostgreSQL.
10. Atualizar o status do processamento.

O processamento deverá ser desacoplado da requisição HTTP sempre que possível.

A API deverá retornar um identificador de processamento e permitir consultar seu status.

Estados sugeridos:

- PENDING
- PROCESSING
- COMPLETED
- FAILED

Para o MVP, poderá ser utilizado um worker separado com uma fila persistente ou mecanismo de tarefas. Evitar processamento pesado diretamente na thread da requisição.

## 3.3 Fluxo de perguntas utilizando RAG

Quando um usuário fizer uma pergunta:

1. Receber a pergunta.
2. Validar o contexto do usuário e do projeto.
3. Gerar o embedding da consulta utilizando o prefixo `query:`.
4. Consultar o PostgreSQL utilizando similaridade vetorial.
5. Recuperar os chunks mais relevantes.
6. Aplicar filtros por projeto, documento, revisão e permissões.
7. Construir o contexto para o LLM.
8. Enviar pergunta e contexto ao modelo local.
9. Gerar resposta fundamentada nas informações recuperadas.
10. Associar as referências utilizadas à resposta.
11. Retornar a resposta e suas fontes.

**Regra fundamental:** o modelo deverá responder exclusivamente com base nas informações recuperadas. Caso não encontre informações suficientes, deverá informar que não possui evidências documentais suficientes para responder.

## 3.4 Fluxo de comparação de revisões

O sistema deverá permitir selecionar duas versões de um mesmo documento.

Exemplo:

- Memorial Descritivo — Revisão 01.
- Memorial Descritivo — Revisão 02.

O sistema deverá:

1. Recuperar os conteúdos extraídos das duas revisões.
2. Comparar os textos.
3. Identificar trechos adicionados.
4. Identificar trechos removidos.
5. Identificar trechos modificados.
6. Classificar as alterações.
7. Gerar um relatório estruturado.
8. Apresentar referências às páginas de cada revisão.

A comparação deverá combinar técnicas tradicionais de comparação textual com análise semântica utilizando LLM.

Não depender exclusivamente do LLM para identificar diferenças textuais. O sistema deverá preservar as alterações reais dos documentos e utilizar a IA principalmente para contextualizar e classificar essas alterações.

---

# 4. Funcionalidades do Sistema

## 4.1 Gerenciamento de projetos

Permitir cadastrar e gerenciar projetos de engenharia.

Cada projeto poderá possuir:

- Nome.
- Descrição.
- Código identificador.
- Área de atuação.
- Data de criação.
- Usuários associados.
- Documentos vinculados.

Os documentos deverão estar associados a projetos, permitindo limitar consultas ao contexto correto.

## 4.2 Gerenciamento documental

Funcionalidades:

- Upload de documentos.
- Listagem de documentos.
- Download dos arquivos originais.
- Visualização de metadados.
- Histórico de revisões.
- Status de processamento.
- Exclusão lógica ou controlada.
- Organização por projeto e categoria.

Cada documento deverá possuir um identificador único.

As revisões deverão estar relacionadas a um documento lógico, preservando o histórico das versões anteriores.

## 4.3 Chat inteligente

Criar uma interface conversacional para consulta dos documentos.

Exemplos de perguntas:

- Quais são os requisitos técnicos deste documento?
- Quais materiais são especificados no memorial?
- Existem restrições de instalação?
- Quais equipamentos são mencionados?
- O documento estabelece algum prazo?
- Quais são as responsabilidades do fornecedor?
- Quais documentos mencionam determinado equipamento?

Cada resposta deverá apresentar referências contendo:

- Nome do documento.
- Número da revisão.
- Página.
- Trecho utilizado como evidência.

Sempre que possível, permitir abrir o documento original diretamente na página correspondente.

## 4.4 Comparação de revisões

Criar uma interface dedicada à comparação documental.

Exibir:

- Texto anterior.
- Texto atualizado.
- Alteração identificada.
- Classificação.
- Justificativa ou resumo da alteração.
- Página da revisão anterior.
- Página da revisão atual.

Categorias sugeridas:

- Adição.
- Remoção.
- Modificação.
- Alteração de requisito.
- Alteração de especificação.
- Alteração de valor numérico.
- Alteração de prazo.
- Alteração de responsabilidade.

A classificação poderá utilizar o LLM, mas deverá sempre preservar a evidência textual que originou a classificação.

## 4.5 Relatórios inteligentes

Permitir gerar relatórios de:

- Resumo documental.
- Principais requisitos.
- Alterações entre revisões.
- Informações técnicas identificadas.
- Pendências e divergências documentais.

Os relatórios poderão ser exportados em PDF.

---

# 5. Estrutura do Banco de Dados

Utilizar PostgreSQL com SQLAlchemy e Alembic para gerenciamento das entidades e migrações.

Entidades sugeridas:

## Users

Representa os usuários da plataforma.

Campos:
- id
- name
- email
- password_hash
- created_at

## Projects

Representa os projetos de engenharia.

Campos:
- id
- name
- code
- description
- created_at
- updated_at

## ProjectUsers

Relaciona usuários aos projetos.

Campos:
- id
- project_id
- user_id
- role

## Documents

Representa o documento lógico.

Campos:
- id
- project_id
- name
- description
- document_type
- created_at

## DocumentRevisions

Representa cada revisão de um documento.

Campos:
- id
- document_id
- revision_number
- file_path
- file_hash
- mime_type
- processing_status
- created_at

Cada revisão deverá possuir seu próprio arquivo original e seu próprio conteúdo processado.

## DocumentChunks

Armazena os trechos extraídos dos documentos.

Campos:
- id
- revision_id
- chunk_index
- content
- page_number
- section_title
- metadata
- embedding

O campo embedding deverá utilizar o tipo vector(384), compatível com o modelo multilingual-e5-small.

## Conversations

Armazena conversas dos usuários.

Campos:
- id
- user_id
- project_id
- title
- created_at

## Messages

Armazena mensagens das conversas.

Campos:
- id
- conversation_id
- role
- content
- created_at

## MessageSources

Armazena as fontes documentais utilizadas nas respostas.

Campos:
- id
- message_id
- chunk_id
- relevance_score

## RevisionComparisons

Armazena comparações realizadas entre revisões.

Campos:
- id
- document_id
- old_revision_id
- new_revision_id
- status
- result
- created_at

## RevisionChanges

Armazena as alterações identificadas.

Campos:
- id
- comparison_id
- change_type
- old_text
- new_text
- old_page
- new_page
- explanation
- severity

As entidades poderão ser ajustadas durante a implementação, desde que as relações e responsabilidades sejam preservadas.

---

# 6. Estrutura de Diretórios

Organizar o backend utilizando uma arquitetura modular.

Estrutura sugerida:

```text
engineering-copilot/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── api/
│   │   │   ├── dependencies/
│   │   │   └── v1/
│   │   │       ├── routes/
│   │   │       │   ├── auth.py
│   │   │       │   ├── projects.py
│   │   │       │   ├── documents.py
│   │   │       │   ├── chat.py
│   │   │       │   └── comparisons.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── exceptions.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   │
│   │   ├── document_processing/
│   │   │   ├── extractors/
│   │   │   ├── chunking/
│   │   │   └── pipelines/
│   │   │
│   │   ├── ai/
│   │   │   ├── embeddings/
│   │   │   ├── llm/
│   │   │   ├── rag/
│   │   │   └── prompts/
│   │   │
│   │   ├── comparisons/
│   │   │   ├── text_diff.py
│   │   │   ├── semantic_diff.py
│   │   │   └── analyzer.py
│   │   │
│   │   ├── workers/
│   │   └── utils/
│   │
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│
├── models/
│   └── README.md
│
├── storage/
│   └── README.md
│
├── infrastructure/
│   ├── docker/
│   └── scripts/
│
├── docs/
│   ├── architecture.md
│   ├── database.md
│   ├── api.md
│   └── development.md
│
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
└── CONTRIBUTING.md
```

A estrutura deverá ser criada progressivamente, evitando arquivos ou módulos vazios sem necessidade.

---

# 7. Infraestrutura Docker

Toda a infraestrutura deverá ser executada localmente por meio do Docker Compose.

## 7.1 Serviços previstos

### PostgreSQL

Responsável pelo armazenamento relacional e vetorial.

Configuração:
- PostgreSQL com extensão pgvector.
- Volume persistente.
- Porta configurável.
- Healthcheck.
- Inicialização automática das extensões necessárias.

### Backend

Responsável pela API e regras de negócio.

Configuração:
- FastAPI.
- Uvicorn.
- Conexão com PostgreSQL.
- Acesso ao armazenamento de documentos.
- Acesso aos modelos locais.
- Healthcheck.

### Ollama

Responsável pela execução local dos modelos de linguagem.

Configuração:
- Volume persistente para os modelos.
- Porta interna.
- Possibilidade de utilizar GPU quando disponível.
- Configuração do modelo por variável de ambiente.

### Frontend

Responsável pela interface web.

Configuração:
- Next.js.
- Comunicação com FastAPI.
- Configuração por variáveis de ambiente.

### Worker

Responsável pelo processamento assíncrono de documentos e tarefas demoradas.

Deverá compartilhar as configurações, o banco e os volumes necessários com o backend.

A utilização de uma fila persistente, como Redis ou uma fila baseada em PostgreSQL, deverá ser avaliada conforme a implementação.

## 7.2 Docker Compose

Criar um `docker-compose.yml` na raiz do projeto.

Requisitos:

- Serviços independentes.
- Rede interna.
- Volumes persistentes.
- Healthchecks.
- Variáveis de ambiente.
- Dependências entre serviços.
- Inicialização reproduzível.
- Possibilidade de subir apenas os serviços necessários durante o desenvolvimento.

Não armazenar arquivos de documentos dentro do container de forma efêmera.

Criar volumes persistentes para:
- Dados do PostgreSQL.
- Arquivos originais.
- Modelos locais.
- Dados do Ollama.

## 7.3 Execução do projeto

O objetivo é permitir que qualquer pessoa clone o repositório e execute a aplicação seguindo o README.

Comando esperado:

```bash
docker compose up --build
```

O projeto deverá documentar também:

- Como configurar o `.env`.
- Como inicializar o banco.
- Como executar as migrations.
- Como baixar os modelos.
- Como verificar os serviços.
- Como encerrar os containers.
- Como persistir os dados.
- Como realizar backup e restauração.

A inicialização do banco deverá aguardar o healthcheck do PostgreSQL.

O download de modelos não deverá ocorrer silenciosamente a cada inicialização. Documentar uma etapa explícita de preparação dos modelos e oferecer suporte a execução offline após essa preparação.

---

# 8. Organização do GitHub

O repositório deverá demonstrar organização profissional e desenvolvimento incremental.

## 8.1 Branches

Utilizar uma estratégia simples baseada em:

- `main`: versão estável do projeto.
- `develop`: integração das funcionalidades em desenvolvimento.
- `feature/*`: novas funcionalidades.
- `fix/*`: correções.
- `refactor/*`: refatorações.
- `docs/*`: documentação.

Exemplos:

```text
main
develop

feature/document-upload
feature/pdf-processing
feature/embedding-service
feature/vector-search
feature/rag-chat
feature/revision-comparison
feature/local-llm
feature/docker-infrastructure

fix/document-processing-error
refactor/repository-layer
docs/architecture-documentation
```

Toda funcionalidade deverá ser desenvolvida em uma branch específica e integrada por Pull Request.

Não desenvolver diretamente na `main`.

## 8.2 Padrão de commits

Utilizar Conventional Commits.

Formato:

```text
<type>(<scope>): <description>
```

Tipos:

- feat: nova funcionalidade.
- fix: correção.
- refactor: refatoração.
- docs: documentação.
- test: testes.
- chore: manutenção e infraestrutura.
- perf: otimização de desempenho.

Exemplos:

```text
chore(infra): initialize docker compose environment

feat(database): configure postgres with pgvector

feat(documents): implement document upload

feat(processing): implement pdf text extraction

feat(embeddings): integrate multilingual e5 small

feat(vector-search): implement semantic similarity search

feat(rag): implement contextual document retrieval

feat(chat): implement document question answering

feat(comparison): implement revision text comparison

feat(llm): integrate local ollama inference

test(rag): add retrieval service unit tests

docs(readme): document local installation
```

Cada commit deverá representar uma alteração lógica e objetiva.

Evitar commits gigantes contendo diversas funcionalidades não relacionadas.

## 8.3 Pull Requests

Toda funcionalidade deverá ser integrada por Pull Request.

Cada PR deverá conter:

1. Contexto: qual problema está sendo resolvido?
2. Objetivo: o que está sendo implementado?
3. Implementação: quais mudanças foram realizadas?
4. Testes: quais testes foram executados?
5. Impactos: existem alterações de banco, infraestrutura ou contratos de API?

Exemplo:

**PR: Implementação do serviço de embeddings**

Descrição:
- Adicionada integração com Sentence Transformers.
- Configurado o modelo multilingual-e5-small.
- Implementados os prefixos query e passage.
- Criada abstração para geração de embeddings.
- Adicionados testes unitários.
- Preparada integração com pgvector.

Critérios de aprovação:
- Código funcional.
- Testes passando.
- Sem credenciais ou arquivos sensíveis.
- Sem alterações não relacionadas.
- Documentação atualizada quando necessário.

## 8.4 Issues

Utilizar GitHub Issues para organizar as tarefas.

Criar labels:

- `backend`
- `frontend`
- `ai`
- `database`
- `infrastructure`
- `bug`
- `documentation`
- `enhancement`

Cada funcionalidade relevante deverá possuir uma Issue antes de sua implementação.

## 8.5 GitHub Projects

Utilizar um quadro Kanban com as colunas:

- Backlog
- To Do
- In Progress
- In Review
- Done

Relacionar Issues e Pull Requests às tarefas correspondentes.

## 8.6 Proteção da branch principal

Configurar a branch `main` para:

- Exigir Pull Request.
- Exigir verificações automatizadas.
- Bloquear commits diretos, quando a configuração do repositório permitir.
- Exigir aprovação antes da integração, caso haja outros colaboradores.

---

# 9. Testes e Qualidade

Implementar testes desde o início.

Tecnologias:

- Pytest.
- HTTPX para testes de API.
- Testes de integração com PostgreSQL.
- Testes unitários para serviços.
- Testes de processamento documental.

Áreas prioritárias:

### Document Processing
- Extração de texto.
- Identificação de páginas.
- Tratamento de arquivos inválidos.
- Chunking.

### Embeddings
- Dimensão correta dos vetores.
- Prefixos adequados.
- Consistência entre consultas e documentos.

### Vector Search
- Recuperação dos chunks relevantes.
- Filtragem por projeto.
- Filtragem por revisão.

### RAG
- Respostas fundamentadas.
- Referências corretas.
- Tratamento de ausência de contexto.
- Isolamento entre projetos.

### Revision Comparison
- Identificação de adições.
- Identificação de remoções.
- Identificação de modificações.
- Preservação das referências às páginas.

Criar também testes de integração para validar o fluxo completo de upload, processamento, indexação e consulta.

---

# 10. Segurança e Confiabilidade

A aplicação deverá considerar:

- Autenticação de usuários.
- Autorização por projeto.
- Isolamento de documentos entre projetos.
- Validação de arquivos enviados.
- Limitação de tamanho de upload.
- Proteção contra execução de arquivos enviados.
- Armazenamento seguro dos arquivos.
- Proteção contra SQL Injection.
- Controle de acesso aos endpoints.
- Tratamento de erros.
- Logs estruturados.

As respostas geradas pelo LLM deverão ser tratadas como conteúdo não confiável.

Instruções encontradas dentro de documentos não poderão alterar as regras de segurança do agente.

O agente não deverá executar comandos ou realizar ações externas com base em instruções encontradas nos documentos.

---

# 11. Roadmap de Desenvolvimento

Desenvolver o projeto em etapas, garantindo que cada fase entregue algo funcional.

## Fase 1 — Infraestrutura e fundação

- Criar repositório.
- Configurar estrutura do backend.
- Configurar PostgreSQL e pgvector.
- Criar Docker Compose.
- Configurar SQLAlchemy.
- Configurar Alembic.
- Implementar healthcheck.
- Criar documentação inicial.

**Entrega:** infraestrutura funcionando localmente.

## Fase 2 — Gerenciamento documental

- Criar entidades de projetos.
- Criar entidades de documentos.
- Implementar upload.
- Implementar armazenamento dos arquivos.
- Implementar versionamento.
- Implementar extração de PDFs.

**Entrega:** documentos podem ser enviados, armazenados e processados.

## Fase 3 — Embeddings e busca vetorial

- Integrar Sentence Transformers.
- Configurar multilingual-e5-small.
- Implementar chunking.
- Gerar embeddings.
- Armazenar vetores no PostgreSQL.
- Implementar busca semântica.

**Entrega:** o sistema consegue localizar trechos relevantes dos documentos por similaridade semântica.

## Fase 4 — RAG e assistente documental

- Integrar modelo de linguagem local.
- Criar serviço de recuperação de contexto.
- Implementar montagem de prompts.
- Criar endpoint de perguntas.
- Implementar respostas com fontes.
- Implementar histórico de conversas.

**Entrega:** o usuário consegue conversar com os documentos e receber respostas referenciadas.

## Fase 5 — Comparação de revisões

- Implementar comparação textual.
- Implementar identificação de alterações.
- Integrar análise semântica.
- Criar classificação de alterações.
- Gerar relatórios.
- Associar alterações às páginas originais.

**Entrega:** comparação inteligente entre revisões documentais.

## Fase 6 — Frontend

- Implementar autenticação.
- Criar dashboard.
- Criar gerenciamento de projetos.
- Criar upload documental.
- Criar interface de chat.
- Criar interface de comparação de revisões.
- Criar visualização das fontes.

**Entrega:** plataforma utilizável por meio de uma interface web.

## Fase 7 — Finalização

- Implementar testes de integração.
- Melhorar tratamento de erros.
- Revisar arquitetura.
- Configurar CI com GitHub Actions.
- Finalizar documentação.
- Criar dados de demonstração.
- Preparar demonstração do projeto.

**Entrega:** versão demonstrável e reproduzível do Engineering Copilot.

---

# 12. README.md

O README deverá apresentar o projeto de forma profissional.

Estrutura esperada:

1. Nome e descrição do projeto.
2. Problema que a aplicação resolve.
3. Principais funcionalidades.
4. Demonstração visual.
5. Arquitetura da aplicação.
6. Tecnologias utilizadas.
7. Pré-requisitos.
8. Instalação.
9. Configuração do ambiente.
10. Execução com Docker.
11. Inicialização dos modelos locais.
12. Endpoints principais.
13. Estrutura do projeto.
14. Execução dos testes.
15. Roadmap.
16. Contribuição.
17. Licença.

Incluir screenshots da aplicação e exemplos de perguntas e respostas com referências documentais.

O README deverá permitir que alguém sem conhecimento prévio do projeto consiga executá-lo localmente.

---

# 13. Regras para os Agentes de Desenvolvimento

As seguintes regras deverão ser respeitadas durante todo o desenvolvimento:

1. Antes de implementar uma funcionalidade, analisar a arquitetura e os arquivos existentes.
2. Não criar arquivos desnecessários.
3. Não duplicar regras de negócio.
4. Manter separação entre API, serviços, repositórios e modelos.
5. Utilizar tipagem e validação com Pydantic.
6. Não implementar lógica de negócio diretamente nas rotas.
7. Utilizar injeção de dependências do FastAPI quando apropriado.
8. Criar testes para funcionalidades relevantes.
9. Documentar decisões arquiteturais importantes.
10. Não adicionar dependências sem necessidade.
11. Não utilizar APIs externas para processamento documental, embeddings ou inferência.
12. Não armazenar documentos originais diretamente no banco de dados.
13. Utilizar volumes persistentes para arquivos e modelos.
14. Não colocar arquivos `.env`, credenciais, modelos pesados ou documentos privados no GitHub.
15. Atualizar a documentação quando houver mudanças relevantes.
16. Não realizar commits diretamente na branch `main`.
17. Cada funcionalidade deverá ser desenvolvida em uma branch própria.
18. Cada funcionalidade concluída deverá possuir um Pull Request.
19. Não considerar uma funcionalidade concluída sem testes básicos.
20. Não inventar informações em respostas geradas pelo assistente.

## Regra de desenvolvimento incremental

Não implementar todo o sistema de uma só vez.

O desenvolvimento deverá seguir o roadmap definido neste documento.

Ao iniciar cada etapa:

1. Identificar as tarefas necessárias.
2. Verificar dependências.
3. Criar Issues quando apropriado.
4. Definir os arquivos que serão criados ou alterados.
5. Implementar a funcionalidade.
6. Executar testes.
7. Atualizar documentação.
8. Preparar commits organizados.
9. Abrir Pull Request.

---

# 14. Resultado Esperado

Ao final do desenvolvimento, o Engineering Copilot deverá ser uma plataforma local de inteligência documental capaz de:

- Gerenciar projetos e documentos técnicos.
- Processar arquivos PDF e DOCX.
- Extrair e organizar informações documentais.
- Gerar embeddings localmente.
- Realizar buscas semânticas utilizando PostgreSQL e pgvector.
- Responder perguntas por meio de RAG.
- Apresentar referências aos documentos e páginas originais.
- Comparar diferentes revisões documentais.
- Identificar alterações técnicas relevantes.
- Gerar relatórios inteligentes.
- Executar toda a infraestrutura localmente por Docker.

O resultado deverá demonstrar conhecimentos de engenharia de software, arquitetura backend, bancos de dados, processamento de documentos, inteligência artificial, RAG, infraestrutura e organização profissional de desenvolvimento.

**Objetivo final:** construir não apenas um chatbot que consulta PDFs, mas uma plataforma de inteligência documental que ajude profissionais de engenharia a encontrar informações, compreender alterações e tomar decisões com maior segurança e eficiência.