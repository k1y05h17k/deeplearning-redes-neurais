# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 4 — Implementação incremental |
| Lote | 1 — Fundação e camada de agentes |
| Tarefa atual | nenhuma em execução (Lote 1 implementado; T-002, T-003, T-004 em revisão) |
| Branch de trabalho | `task/T-004-state-and-adrs` (empilhada sobre T-003 → T-002 → `main`) |
| Último gate concluído | Gate B (2026-11-20) |
| Próximo gate | MERGE do Lote 1 (humano) |

## Gates

| Gate | Data | Escopo | Aprovação |
|---|---|---|---|
| Fase 1 (auditoria) | 2026-11-20 | Relatório de discovery | Usuário: "aprovado" |
| A | 2026-11-20 | ADR-0001: LEVEL 1, uv, Docker cpu/rocm, tracking local, Git local + `make ci`, 3 subagentes revisores, catálogo ENG-* ativo/condicional | Usuário: "ok" |
| B | 2026-11-20 | Backlog completo (Lotes 1–4) como plano + execução do Lote 1 (git init, commits locais em branches) | Usuário: "ok" |

## Última decisão aprovada

Gate B: backlog dos Lotes 1–4 aprovado como plano; somente o Lote 1 autorizado para execução.
Lotes 2, 3 e 4 exigem ordem explícita antes de iniciar.

## Pendências

- Merge gate do Lote 1: integrar `task/T-002-agent-layer`, `task/T-003-tool-adapters`,
  `task/T-004-state-and-adrs` na `main` (fast-forward, nesta ordem) — requer ok do usuário.
- Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).

## Bloqueadores

nenhum

## Próxima ação

Aguardar ok do usuário para o merge do Lote 1. Depois, aguardar ordem para iniciar o Lote 2
(T-005), que fará download de imagens Docker e pacotes PyPI.
