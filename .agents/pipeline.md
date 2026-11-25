# Pipeline de desenvolvimento

```
DISCOVERY → REQUIREMENTS → ARCHITECTURE → [GATE A] → TASK PLANNING → [GATE B]
→ IMPLEMENTATION → [AUTO GATE] → QA → TECH LEAD REVIEW → DOCUMENTATION
→ [MERGE GATE] → STATE UPDATE
```

## 1. Etapas

| Etapa | Papéis típicos | Saída obrigatória |
|---|---|---|
| Discovery | Orchestrator (+ MLOps se envolver ambiente) | Relatório de auditoria, sem alterar arquivos |
| Requirements | Product Owner | `docs/requirements/` com requisitos, critérios de aceite, dúvidas |
| Architecture | Software Architect, ML Architect (se ML) | Proposta + ADR(s) |
| Task Planning | Orchestrator | Tarefas em `docs/agents/tasks/` + `BACKLOG.md` |
| Implementation | Papel executor da tarefa | Commits na branch da tarefa + handoff |
| QA | QA Engineer | Testes/verificações executados + evidências |
| Tech Lead Review | Tech Lead Reviewer | `APPROVED` / `CHANGES_REQUESTED` / `BLOCKED` |
| Documentation | Documentation Engineer (se a doc foi afetada) | Docs afetadas atualizadas |
| State Update | Orchestrator | `STATE.md` + `runlog.md` atualizados; após o merge gate, commit `chore(state)` direto na `main` (exceção à regra de merges; a outra é o bootstrap da T-001, registrado no `STATE.md`) |

## 2. Gates

| Gate | Tipo | Aprova | Critério |
|---|---|---|---|
| **A** | Humano | Arquitetura e escopo | Aprovação explícita do usuário, registrada em `STATE.md` |
| **B** | Humano, **por lote** | Plano: arquivos, dependências, riscos, aceite, rollback, complexidade | Aprovação explícita do lote |
| **AUTO** | Automático, bloqueante | `make check` (a partir do Lote 2) | Saída sem erros; falha bloqueia QA |
| **MERGE** | Humano | Merge local da branch na `main` | Tech Lead `APPROVED` + ok explícito do usuário |

Até o Lote 2 existir, o AUTO gate é substituído pelas verificações listadas na tarefa.

## 3. Ativação seletiva

Os 12 papéis são capacidades. O orquestrador escolhe o **menor conjunto** necessário conforme a
matriz de ativação, cuja única fonte é `orchestrator.md` §3.

## 4. Definição de pronto (tarefa)

1. Critérios de aceite da tarefa atendidos, com evidência.
2. Gate AUTO verde (ou verificações equivalentes executadas).
3. Revisão do Tech Lead `APPROVED`.
4. Handoffs anexados ao arquivo da tarefa.
5. `STATE.md` e `runlog.md` atualizados.
6. Nenhum arquivo alterado fora do escopo (`git diff --stat main...HEAD`).

## 5. Limite de tentativas e escalonamento

- Tentativa = uma alteração seguida de verificação que falha pelo mesmo problema.
- Após **2 tentativas** malsucedidas:
  1. Interrompa o ciclo e marque a tarefa como `BLOCKED`.
  2. Registre na tarefa: tentativas, comandos, saídas relevantes e hipóteses.
  3. Encaminhe ao Tech Lead Reviewer para análise.
  4. Se a solução exigir decisão fora do escopo aprovado, escale ao usuário com **uma** pergunta.

## 6. Revisão independente

Nenhuma avaliação depende apenas de quem implementou. Ordem de preferência:
1. Revisão cruzada entre ferramentas (Codex revisa trabalho do Claude Code, ou vice-versa).
2. Subagente revisor com contexto isolado (recebe só handoff + diff).
3. Em todos os casos, a evidência final é a saída de comandos executados.

**Integridade dos revisores (ADR-0002):** revisores têm Bash para inspecionar o diff e rodar
verificações, mas não podem alterar o repositório nem a configuração das ferramentas. Antes e
depois de cada revisor, o orquestrador registra e compara:

```bash
git rev-parse HEAD; git status --porcelain --ignored --untracked-files=all; git for-each-ref; git stash list
sha256sum ~/.claude/settings.json 2>&1
# Ignored, untracked files have no "modified" state in Git: hash their content (TD-008).
git ls-files -z -o -i --exclude-standard -- .claude .agents docs AGENTS.md CLAUDE.md \
  ':(glob)**/CLAUDE.local.md' | xargs -0 -r sha256sum
git config --local --list; ls -l .git/hooks; sha256sum .git/hooks/*
# Uncommitted work keeps the same " M"/"??" status whatever its content: hash it too.
git diff --binary HEAD | sha256sum
git ls-files -z -o --exclude-standard | xargs -0 -r sha256sum
```

O `.gitignore` exclui `.claude/`, `.agents/`, `docs/`, `AGENTS.md` e `CLAUDE.md` (decisão do
usuário): arquivo novo nesses caminhos não aparece em `git status` nem em `git diff`, e alteração
nele só é detectada pelo hash acima. O mesmo vale para trabalho não commitado: um arquivo já
modificado (` M`) ou novo (`??`) mantém o status mesmo se o conteúdo mudar, por isso entram o hash
do `git diff HEAD` e o dos não rastreados. Entre a coleta "antes" e a "depois" o orquestrador não edita
arquivos.

Se algo mudou, o veredicto é **descartado**, a mudança é revertida com autorização do usuário e
o fato é registrado na tarefa.
