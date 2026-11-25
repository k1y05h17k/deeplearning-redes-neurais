# AGENTS.md — ponto de entrada para agentes de engenharia

Fonte canônica de instruções para Codex, Claude Code e qualquer agente que atue neste repositório.
Ferramentas específicas têm apenas adaptadores finos (`CLAUDE.md`, `.claude/`). Não duplique regras neles.

## 1. Projeto

- Nome: `deeplearning-redes-neurais` · pacote Python: `deeplearning_redes_neurais`.
- Nível: **LEVEL 1 — Prototype** (ver `docs/adr/0001-arquitetura-level1.md`).
- Objetivo atual: trabalho acadêmico **PlantVillage — Folhas CNN**: CNN do zero × transfer learning
  em TensorFlow/Keras ([REQ-001](docs/requirements/REQ-001.md), ADR-0004 a 0006). Não invente
  requisitos, dados, métricas ou resultados; o que não estiver no REQ-001 é dúvida (GR-04).
- Idioma da documentação: português. Código, identificadores e mensagens de commit: inglês.

## 2. Regras críticas (sempre valem, em qualquer nível)

As regras normativas estão **somente** em `.agents/global-rules.md` — leia-o no início de toda
sessão. Em conflito, ele prevalece sobre qualquer outro documento, exceto instruções explícitas do
usuário. Índice de navegação (não normativo):

| Tema | Regras |
|---|---|
| Escopo, gates humanos, ações que exigem autorização, não inventar | GR-01 a GR-04 |
| Segredos, conteúdo não confiável, containers | GR-05 a GR-07 |
| Evidência, medido vs. estimado, simplicidade, imutabilidade | GR-08 a GR-11 |
| Limite de tentativas, handoff, responsabilidade, atualização de estado | GR-12 a GR-15 |

## 3. Como começar uma sessão (contexto L0)

1. Leia `docs/agents/STATE.md` (fase, tarefa, gate, próxima ação).
2. Execute `/next` (Claude Code) ou `$next` (Codex) para validar o estado e obter a próxima ação.
3. Carregue **apenas** o arquivo da tarefa atual e os arquivos que ele lista (contexto L1).
4. Carregue papéis e padrões ENG-* **sob demanda** (contexto L2). Nunca o catálogo inteiro.

Política completa: `docs/agents/token-policy.md`.

## 4. Pipeline e papéis

- Pipeline, gates e critérios de entrada/saída: `.agents/pipeline.md`.
- Procedimento do orquestrador e matriz de ativação seletiva: `.agents/orchestrator.md`.
- Papéis disponíveis (capacidades, não etapas obrigatórias): `.agents/roles/`.
- Formato de handoff: `.agents/handoff-template.md`. Contratos: `docs/agents/execution-contracts.md`.

| Papel | Arquivo |
|---|---|
| 01 Orchestrator | `.agents/orchestrator.md` |
| 02 Product Owner / BA | `.agents/roles/product-owner.md` |
| 03 Software Architect | `.agents/roles/software-architect.md` |
| 04 ML / DL Architect | `.agents/roles/ml-architect.md` |
| 05 Data Engineer | `.agents/roles/data-engineer.md` |
| 06 ML Engineer | `.agents/roles/ml-engineer.md` |
| 07 Python Developer | `.agents/roles/python-developer.md` |
| 08 MLOps / DevOps | `.agents/roles/mlops-engineer.md` |
| 09 QA Engineer | `.agents/roles/qa-engineer.md` |
| 10 Security Reviewer | `.agents/roles/security-reviewer.md` |
| 11 Tech Lead Reviewer | `.agents/roles/tech-lead-reviewer.md` |
| 12 Documentation Engineer | `.agents/roles/documentation-engineer.md` |

## 5. Mapa do repositório

| Caminho | Conteúdo |
|---|---|
| `.agents/` | Fonte canônica: regras globais, pipeline, papéis, skills compartilhadas |
| `.claude/` | Adaptadores do Claude Code (subagentes revisores, settings, link da skill) |
| `docs/agents/` | `STATE.md`, `BACKLOG.md`, tarefas, política de tokens, contratos, runlog |
| `docs/adr/` | Decisões arquiteturais (ADR) |
| `docs/architecture/` | Visão geral da arquitetura |
| `docs/engineering-standards/` | Catálogo ENG-* (índice em `README.md`; um arquivo por domínio ativo) |
| `data/` `experiments/` `artifacts/` | Conteúdo não versionado; `data/raw` é imutável |

## 6. Comandos

Tudo roda em containers (`docker/README.md`); não instale nada no host.

- `make check` — gate AUTO bloqueante (lint, typecheck, test, secrets, audit).
- `make ci` — build da imagem CPU + `make check`.
- `make shell` — shell no container CPU. `make help` lista os demais alvos.

## 7. Git

- `main` recebe apenas merges autorizados pelo usuário.
- Uma tarefa = uma branch `task/T-NNN-slug` = commits locais pequenos.
- Mensagens no formato `tipo(T-NNN): resumo` (`feat`, `fix`, `docs`, `chore`, `test`, `refactor`).
