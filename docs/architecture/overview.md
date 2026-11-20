# Visão geral da arquitetura

Decisões e justificativas: [ADR-0001](../adr/0001-arquitetura-level1.md). Este documento descreve
apenas a forma atual do sistema.

## Componentes (estado em 2026-11-20)

```
                ┌──────────────────────────── Camada de agentes (engenharia) ───────────────┐
 Usuário ──►    │ AGENTS.md ─► .agents/ (regras, pipeline, papéis, skills)                  │
 (gates A/B,    │      ▲                ▲                                                   │
  merge)        │ CLAUDE.md        .claude/agents (revisores) · .claude/skills/next (link)  │
                │ Codex (lê AGENTS.md e .agents/skills)                                     │
                │ Estado: docs/agents/{STATE, BACKLOG, tasks/, runlog}                       │
                └────────────────────────────────────────────────────────────────────────────┘
                ┌──────────────────────────── Ambiente (Lote 2) ─────────────────────────────┐
                │ Docker: perfil cpu (padrão) · perfil rocm (opcional) · make check / ci     │
                └────────────────────────────────────────────────────────────────────────────┘
                ┌──────────────────────────── Código (Lotes 3–4) ────────────────────────────┐
                │ src/deeplearning_redes_neurais: config · logging · seeding · device · runs │
                │ tests/unit · tests/ml                                                      │
                └────────────────────────────────────────────────────────────────────────────┘
 Persistência: data/{raw,interim,processed} · experiments/<run_id>/ · artifacts/  (não versionados)
```

## Limites e dependências

- A camada de agentes não depende de código; o código não depende da camada de agentes.
- Configuração específica de ferramenta (`.claude/`) só referencia `.agents/`; nunca o inverso.
- Não há banco de dados, API, serviço persistente ou agente de aplicação (N/A no LEVEL 1).

## Estado dos componentes

| Componente | Estado |
|---|---|
| Esqueleto do repositório | Implementado (T-001) |
| Camada canônica de agentes | Implementado (T-002) |
| Adaptadores Claude Code / Codex | Implementado (T-003); endurecimento de permissões: T-003a |
| Estado, contratos e ADRs | Implementado (T-004) |
| Ambiente Docker | Implementado (T-005 deps, T-006 perfil `cpu`, T-007 perfil `rocm` validado) |
| Catálogo ENG-* | Implementado na T-008 (aguardando merge); débito técnico em `tech-debt.md` |
| Núcleo da biblioteca | Implementado (T-009, T-010) |
| Validação do framework | Planejado (Lote 4) |
