# Backlog

Status conforme `execution-contracts.md` §1. Detalhes de cada tarefa em `tasks/T-NNN.md`
(criado quando o lote é iniciado).

## Lote 1 — Fundação e camada de agentes · Gate B: aprovado (2026-11-20) · T-003a e T-003b autorizadas (2026-11-20)

| ID | Título | Status | Cx | Risco |
|---|---|---|---|---|
| T-001 | Repositório e esqueleto | DONE | S | BAIXO |
| T-002 | Camada canônica de agentes | DONE | M | BAIXO |
| T-003 | Adaptadores Claude Code / Codex | DONE | M | BAIXO |
| T-004 | Estado, contratos e ADRs | DONE | S | BAIXO |
| T-003a | Endurecimento de permissões (achados MEDIUM/LOW do Security na T-003) | DONE | S | BAIXO |
| T-003b | Fechar lacunas LOW de permissão (ADR-0002) | DONE | S | BAIXO |

## Lote 2 — Ambiente reproduzível · Gate B: aprovado; execução autorizada (2026-11-20; T-005 com container efêmero do uv) · merge: 2026-11-20

| ID | Título | Status | Cx | Risco |
|---|---|---|---|---|
| T-005 | `pyproject.toml` + `uv.lock` (lock gerado no container) | DONE | M | MÉDIO |
| T-006 | `Dockerfile.cpu`, `compose.yaml` (perfil `cpu`), `.dockerignore`, `Makefile` | DONE | M | MÉDIO |
| T-007 | Spike ROCm: `Dockerfile.rocm`, perfil `rocm`, `scripts/gpu_check.py`, ADR-0003 | DONE | L | MÉDIO |

## Lote 3 — Catálogo ENG-* e núcleo · Gate B: plano aprovado; execução autorizada (2026-11-20)

| ID | Título | Status | Cx | Risco |
|---|---|---|---|---|
| T-008 | Catálogo `docs/engineering-standards/` (índice + domínios ativos) | AWAITING_MERGE | L | BAIXO |
| T-009 | `config`, `seeding`, `logging`, `device` + `tests/unit` | AWAITING_MERGE | M | BAIXO |
| T-010 | `runs.py` (runs imutáveis) + manifesto de dados + testes | AWAITING_MERGE | M | BAIXO |

## Lote 4 — Validação do framework · Gate B: plano aprovado; execução **não autorizada** (requer ordem explícita)

| ID | Título | Status | Cx | Risco |
|---|---|---|---|---|
| T-011 | `tests/ml` com modelo sintético mínimo; marcadores `gpu`/`slow` | TODO | M | BAIXO |
| T-012 | `agent-evaluation.md`: métricas e 6 cenários controlados | TODO | M | BAIXO |
| T-013 | Demonstração ponta a ponta com dados sintéticos + retomada via `/next` | TODO | M | MÉDIO |

Dependências: Lote 1 → 2 → 3 → 4. Falha da T-007 não bloqueia T-008+ (segue perfil `cpu`).
