# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 4 — Implementação incremental |
| Lote | 1 — Fundação e camada de agentes |
| Tarefa atual | T-003a — Endurecimento de permissões (`IN_REVIEW`) |
| Branch de trabalho | `task/T-003a-permission-hardening` (base `main`) |
| Último gate concluído | MERGE do Lote 1 (2026-11-20) |
| Próximo gate | Revisões da T-003a (Security, Tech Lead) → MERGE da T-003a (humano) |

## Gates

| Gate | Data | Escopo | Aprovação |
|---|---|---|---|
| Fase 1 (auditoria) | 2026-11-20 | Relatório de discovery | Usuário: "aprovado" |
| A | 2026-11-20 | ADR-0001: LEVEL 1, uv, Docker cpu/rocm, tracking local, Git local + `make ci`, 3 subagentes revisores, catálogo ENG-* ativo/condicional | Usuário: "ok" |
| B | 2026-11-20 | Backlog completo (Lotes 1–4) como plano + execução do Lote 1 (git init, commits locais em branches) | Usuário: "ok" |
| MERGE Lote 1 | 2026-11-20 | Fast-forward T-002 → T-003 → T-004 na `main` (`db9e867`) | Usuário: "ok" |
| B (T-003a) | 2026-11-20 | Opção (a) para os achados MEDIUM de segurança: nova tarefa T-003a antes do Lote 2 | Usuário: "ok" |

Exceção registrada: T-001 foi commitada direto na `main` (bootstrap do repositório), aprovada
pelo Tech Lead. Commits de STATE UPDATE após merge gate seguem `pipeline.md` §1.

## Última decisão aprovada

Achados MEDIUM do Security Reviewer (T-003) tratados pela T-003a antes do Lote 2.
Lotes 2, 3 e 4 estão `TODO` e exigem ordem explícita antes de iniciar.

## Pendências

1. Concluir a revisão da T-003a (conferência final do Tech Lead; tentativa 2 de 2).
2. **Decisão do usuário**: lacunas LOW de permissão listadas no ADR-0002 (variantes de `.env`,
   `*.p12`, `credentials*.json`, `git -c … push`, `python -m pip`, `uv add/sync`, `conda`,
   `git checkout .`, `git stash drop/clear`) — aplicar numa tarefa ou aceitar como residual.
3. Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).

## Bloqueadores

nenhum

## Próxima ação

Implementar a T-003a na branch `task/T-003a-permission-hardening`, rodar Security e Tech Lead,
e pedir ok do usuário para o merge. Depois, aguardar ordem explícita para iniciar o Lote 2.
