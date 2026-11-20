# Política de contexto e tokens

## 1. Princípio

Cada agente recebe o **mínimo suficiente** para cumprir a tarefa. Contexto extra custa tokens e
reduz aderência às instruções.

## 2. Camadas de contexto

| Camada | Conteúdo | Quando carregar |
|---|---|---|
| **L0** — global | `AGENTS.md` (+ `CLAUDE.md` no Claude Code), `docs/agents/STATE.md` | Sempre (início da sessão) |
| **L1** — tarefa | `docs/agents/tasks/T-NNN.md` + arquivos listados nela + IDs ENG-* | Ao iniciar a tarefa |
| **L2** — especializado | Arquivo do papel, arquivo do domínio ENG-*, ADR específico | Sob demanda, quando o papel é acionado |

Nunca carregar: catálogo ENG-* inteiro, todos os papéis, todos os ADRs, histórico integral de
sessões anteriores, conteúdo de `data/`, `experiments/` ou `artifacts/` (só metadados).

## 3. Orçamentos (diretrizes configuráveis)

Os CLIs interativos não impõem limite por tarefa; estes valores orientam o orquestrador e são
revisados com base no `runlog.md`.

| Item | Limite-alvo |
|---|---|
| L0 total (`AGENTS.md` + `CLAUDE.md` + `STATE.md`) | ≤ 4.000 tokens estimados |
| `AGENTS.md` | ≤ 120 linhas |
| `CLAUDE.md` | ≤ 60 linhas (limite rígido do projeto: < 200) |
| `STATE.md` | ≤ 60 linhas (histórico antigo vai para o `runlog.md`) |
| Arquivo de papel | ≤ 60 linhas |
| Handoff | ≤ 25 linhas |
| Prompt de delegação a subagente | ID da tarefa + handoff anterior + base do diff |
| Subagentes por tarefa | QA + Tech Lead (+ Security se aplicável); nunca todos os papéis |

Estimativa: `tokens ≈ bytes / 4` (heurística; sempre registrada como `estimado`).

## 4. Regras de economia

1. Resumir antes de delegar; delegar referências a arquivos, não conteúdo colado.
2. Reutilizar resultados válidos: não reler arquivos não alterados desde a última leitura.
3. Não reexecutar verificações cujo insumo não mudou (mesmo commit, mesmos arquivos).
4. Identificar execuções repetidas no `runlog.md` (mesma tarefa, mesmo papel, mesma falha).
5. Aproveitar cache das ferramentas quando disponível (prompt caching, sessões retomadas).
6. Parar após 2 tentativas (GR-12) — loops são o maior desperdício de tokens.

## 5. Medição

- **Medido**: valor exibido pela ferramenta (ex.: `/cost` no Claude Code, resumo de uso no Codex).
- **Estimado**: heurística de bytes, sempre marcada como tal.
- **Não medido**: quando nenhum dos dois está disponível. Nunca inventar valores (GR-09).
