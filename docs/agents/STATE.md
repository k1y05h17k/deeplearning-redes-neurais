# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 4 — Implementação incremental |
| Lote | 1 — Fundação e camada de agentes |
| Tarefa atual | nenhuma — Lote 1 concluído (T-001..T-004, T-003a, T-003b em `DONE`) |
| Branch de trabalho | `main` |
| Último gate concluído | MERGE da T-003b (2026-11-20) |
| Próximo gate | Ordem explícita para iniciar o Lote 2 (humano) |

## Gates

| Gate | Data | Escopo | Aprovação |
|---|---|---|---|
| Fase 1 (auditoria) | 2026-11-20 | Relatório de discovery | Usuário: "aprovado" |
| A | 2026-11-20 | ADR-0001: LEVEL 1, uv, Docker cpu/rocm, tracking local, Git local + `make ci`, 3 subagentes revisores, catálogo ENG-* ativo/condicional | Usuário: "ok" |
| B | 2026-11-20 | Backlog completo (Lotes 1–4) como plano + execução do Lote 1 (git init, commits locais em branches) | Usuário: "ok" |
| MERGE Lote 1 | 2026-11-20 | Fast-forward T-002 → T-003 → T-004 na `main` (`db9e867`) | Usuário: "ok" |
| B (T-003a) | 2026-11-20 | Opção (a) para os achados MEDIUM de segurança: nova tarefa T-003a antes do Lote 2 | Usuário: "ok" |
| MERGE T-003a | 2026-11-20 | Fast-forward da T-003a na `main` | Usuário: "1 ok" |
| B (T-003b) | 2026-11-20 | Aplicar as lacunas LOW do ADR-0002 numa tarefa antes do Lote 2 | Usuário: "2a" |
| Risco aceito | 2026-11-20 | LOW residual da T-003b registrado no ADR-0002 | Usuário: "aceitar" |
| MERGE T-003b | 2026-11-20 | Fast-forward da T-003b na `main` | Usuário: "sim" |

Exceção registrada: T-001 foi commitada direto na `main` (bootstrap do repositório), aprovada
pelo Tech Lead. Commits de STATE UPDATE após merge gate seguem `pipeline.md` §1.

## Última decisão aprovada

Lacunas LOW aplicadas (T-003b); LOW residual aceito como risco (ADR-0002).
Lotes 2, 3 e 4 estão `TODO` e exigem ordem explícita antes de iniciar.

## Pendências

1. Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).

## Bloqueadores

nenhum

## Próxima ação

Aguardar ordem explícita do usuário para iniciar o Lote 2 (T-005: `pyproject.toml` + `uv.lock`;
T-006: perfil Docker CPU + `Makefile`; T-007: spike ROCm). O Lote 2 baixa imagens Docker (15–25 GB)
e pacotes PyPI.
