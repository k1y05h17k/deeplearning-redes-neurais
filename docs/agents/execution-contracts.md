# Contratos de execução

Define os formatos que todos os agentes e ferramentas devem respeitar. Fonte única; os demais
documentos referenciam este arquivo.

## 1. Status de tarefa

| Status | Significado | Quem define |
|---|---|---|
| `TODO` | Planejada; execução do lote ainda não autorizada pelo usuário | Orchestrator |
| `READY` | Execução do lote autorizada (Gate B); pode iniciar | Orchestrator |
| `IN_PROGRESS` | Em implementação na branch da tarefa | Orchestrator |
| `IN_REVIEW` | Implementada; em QA / Security / Tech Lead | Orchestrator |
| `AWAITING_MERGE` | Tech Lead `APPROVED`; aguardando ok do usuário para merge | Tech Lead |
| `DONE` | Integrada na `main` e `STATE.md` atualizado | Orchestrator, após ok humano |
| `BLOCKED` | Bloqueador registrado (inclui 2 tentativas falhas) | Qualquer papel |

O mesmo status deve aparecer no `BACKLOG.md`, no arquivo da tarefa e (para a tarefa atual) no
`STATE.md`. Divergência é inconsistência detectada por `/next`.

## 2. Contrato de tarefa (`docs/agents/tasks/T-NNN.md`)

Campos obrigatórios — exatamente as seções de `tasks/_template.md`: tabela (lote, status, branch,
base, complexidade, risco), objetivo, contexto mínimo, escopo (dentro/fora), arquivos permitidos,
critérios de aceite, restrições, padrões ENG-* aplicáveis, papéis acionados (com motivo),
verificações exigidas, rollback, tentativas e `## Handoffs`. As **evidências** ficam no campo
`TESTS` de cada handoff (não há seção separada).

**Arquivos permitidos** é uma lista fechada: qualquer arquivo alterado fora dela é violação de
escopo (GR-01), verificável com `git diff --name-only <base>...HEAD`.

## 3. Contrato de handoff

Formato em `.agents/handoff-template.md`. Requisitos:
- Todos os campos presentes (usar `nenhum` quando vazio).
- `TESTS` contém apenas comandos executados e resultados observados.
- `STATUS: APPROVED` só pode vir do Tech Lead Reviewer.

## 4. Contrato de gate

| Gate | Evidência mínima registrada em `STATE.md` |
|---|---|
| A / B | Data, escopo aprovado, quem aprovou (`usuário`), texto ou resumo da aprovação |
| AUTO | Comando executado e resultado (a partir do Lote 2: `make check`) |
| MERGE | Data, branches integradas, ok explícito do usuário |

## 5. Contrato de registro de execução (`runlog.md`)

Uma linha por participação de papel: data, tarefa, papel, ferramenta, tentativas, resultado,
tokens (`medido: N` · `estimado: ~N` · `não medido`), observações.
