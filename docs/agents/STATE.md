# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 4 — Implementação incremental |
| Lote | 1 — Fundação e camada de agentes |
| Tarefa atual | nenhuma em execução; T-002, T-003, T-004 em `IN_REVIEW` (rodada 2 pendente) |
| Branch de trabalho | `task/T-004-state-and-adrs` (empilhada sobre T-003 → T-002 → `main`) |
| Último gate concluído | Gate B (2026-11-20) |
| Próximo gate | Revisão do Tech Lead (rodada 2) → depois MERGE do Lote 1 (humano) |

## Gates

| Gate | Data | Escopo | Aprovação |
|---|---|---|---|
| Fase 1 (auditoria) | 2026-11-20 | Relatório de discovery | Usuário: "aprovado" |
| A | 2026-11-20 | ADR-0001: LEVEL 1, uv, Docker cpu/rocm, tracking local, Git local + `make ci`, 3 subagentes revisores, catálogo ENG-* ativo/condicional | Usuário: "ok" |
| B | 2026-11-20 | Backlog completo (Lotes 1–4) como plano + execução do Lote 1 (git init, commits locais em branches) | Usuário: "ok" |

Exceção registrada: T-001 foi commitada direto na `main` (bootstrap do repositório), aprovada
pelo Tech Lead.

## Última decisão aprovada

Gate B: backlog dos Lotes 1–4 aprovado como plano; somente o Lote 1 autorizado para execução.
Lotes 2, 3 e 4 estão `TODO` e exigem ordem explícita antes de iniciar.

## Pendências

1. Revisão do Tech Lead, rodada 2, para T-002, T-003, T-004 (correções da rodada 1 aplicadas).
2. **Decisão do usuário**: achados MEDIUM do Security Reviewer na T-003 (permissões em
   `.claude/settings.json` e Bash dos subagentes revisores) — ver `tasks/T-003.md`.
3. Merge gate do Lote 1 (fast-forward T-002 → T-003 → T-004 na `main`) — requer ok do usuário.
4. Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).

## Bloqueadores

nenhum

## Próxima ação

Rodar a revisão do Tech Lead (rodada 2) e apresentar ao usuário: veredicto, decisão sobre os
achados de segurança e pedido de ok para o merge do Lote 1.
