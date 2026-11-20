# STATE

> Fonte de verdade do andamento. Atualizado ao fim de cada tarefa (GR-15). Validar com `/next`.

## Atual

| Campo | Valor |
|---|---|
| Fase | 4 — Implementação incremental |
| Lote | 2 — Ambiente reproduzível |
| Tarefa atual | T-005, T-006, T-007 em `AWAITING_MERGE` (Security e Tech Lead aprovaram) |
| Branch de trabalho | `task/T-007-rocm-spike` (empilhada sobre T-006 → T-005 → `main`) |
| Último gate concluído | MERGE da T-003b (2026-11-20) |
| Próximo gate | MERGE do Lote 2 (humano) |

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

Exceção registrada: T-001 foi commitada direto na `main` (bootstrap do repositório), aprovada
pelo Tech Lead. Commits de STATE UPDATE após merge gate seguem `pipeline.md` §1.

## Última decisão aprovada

Lacunas LOW aplicadas (T-003b); LOW residual aceito como risco (ADR-0002).
Lotes 2, 3 e 4 estão `TODO` e exigem ordem explícita antes de iniciar.

## Pendências

1. Merge gate do Lote 2 (fast-forward T-005 → T-006 → T-007 na `main`) — requer ok do usuário.
2. **Ciência do usuário (desvio do plano do Gate B):** `make audit` falha com **qualquer**
   vulnerabilidade conhecida (o plano dizia só HIGH/CRITICAL; o serviço não informa severidade).
3. Residuais aceitos no LEVEL 1: 83 pacotes AMD fora do PyPI e pacotes dpkg da imagem ROCm sem
   auditoria (ADR-0003); `uv_build` fora do lock; `.env` legível no serviço `dev` (sem rede).
4. Verificação manual pelo usuário: `$next` no Codex (T-003, critério 5).

## Bloqueadores

nenhum

## Próxima ação

Aguardar ok do usuário para o merge do Lote 2. Depois, aguardar ordem explícita para o Lote 3
(T-008 catálogo ENG-*, T-009 núcleo, T-010 runs imutáveis).
