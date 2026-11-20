# .agents — fonte canônica da camada de agentes

Tudo aqui é independente de ferramenta. Adaptadores apenas apontam para estes arquivos.

| Arquivo | Conteúdo |
|---|---|
| `global-rules.md` | Regras que valem para todo agente, em toda tarefa |
| `pipeline.md` | Etapas, gates, critérios de entrada/saída, limite de tentativas, escalonamento |
| `orchestrator.md` | Procedimento do orquestrador e matriz de ativação seletiva |
| `handoff-template.md` | Formato obrigatório de handoff entre papéis |
| `roles/*.md` | Um arquivo por papel (capacidade disponível, não etapa obrigatória) |
| `skills/next/SKILL.md` | Skill `/next` (Claude Code) / `$next` (Codex) — criada na T-003 |

## Adaptadores por ferramenta

| Ferramenta | Como lê esta camada |
|---|---|
| Codex CLI | Lê `AGENTS.md` nativamente; skills em `.agents/skills/` |
| Claude Code | `CLAUDE.md` importa `AGENTS.md`; subagentes revisores em `.claude/agents/` apontam para `roles/`; `.claude/skills/next` é symlink para `skills/next` |

## Regra de manutenção

Mudou uma regra? Altere **somente** o arquivo canônico. Se um adaptador precisar mudar, ele deve
continuar apenas referenciando a fonte, sem copiar conteúdo.
