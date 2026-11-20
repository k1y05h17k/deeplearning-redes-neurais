# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 5 — Validação do framework |
| Lote | 4 — Validação do framework |
| Tarefa atual | T-013 `AWAITING_MERGE` |
| Branch de trabalho | `task/T-013-framework-demo` |
| Último gate concluído | AUTO da T-013 (make ci, saída 0) |
| Próximo gate | MERGE do Lote 4 (humano) |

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
| Execução Lote 2 | 2026-11-20 | Iniciar o Lote 2; T-005 gera o lock em container efêmero do uv (opção a) | Usuário: "sim, opção a" |
| MERGE Lote 2 | 2026-11-20 | Fast-forward T-005 → T-006 → T-007 na `main` (`189cd07`) | Usuário: "ok" |
| Desvio aceito | 2026-11-20 | `make audit` falha com qualquer vulnerabilidade conhecida (o plano do Gate B dizia só HIGH/CRITICAL) | Usuário: "ok" |
| Execução Lote 3 | 2026-11-20 | Iniciar o Lote 3 (T-008 → T-009 → T-010, branches empilhadas) | Usuário: "iniciar lote 3" |
| MERGE Lote 3 | 2026-11-20 | Fast-forward T-008 → T-009 → T-010 na `main` (`0b48ce1`) | Usuário: "ok" |
| Execução Lote 4 | 2026-11-20 | Iniciar T-011 → T-012 → T-013 | Usuário: "autorizado" |

Exceção registrada: T-001 foi commitada direto na `main` (bootstrap do repositório), aprovada
pelo Tech Lead. Commits de STATE UPDATE após merge gate seguem `pipeline.md` §1.

## Última decisão aprovada

Execução do Lote 4 autorizada em 2026-11-20.

## Pendências

1. Residuais aceitos no LEVEL 1: 83 pacotes AMD fora do PyPI e pacotes dpkg da imagem ROCm sem
   auditoria (ADR-0003); `uv_build` fora do lock; `.env` legível no serviço `dev` (sem rede).
2. Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).
3. Opcionais não aplicados: `scripts/` no mypy; fixar `uv_build` exato; hash do conteúdo de
   `.git/hooks` na verificação de integridade; remover branches `task/*` já mescladas.

## Bloqueadores

nenhum

## Próxima ação

Aguardar autorização para integrar T-011 → T-012 → T-013 na main e registrar o handoff da Fase 6.
