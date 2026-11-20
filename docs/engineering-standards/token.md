# ENG-TOKEN — Contexto e tokens

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Política normativa:
`docs/agents/token-policy.md`.

### ENG-TOKEN-001 — Limites de tamanho respeitados
P1 · MEDIUM · auto
- **Regra:** arquivos de contexto obedecem aos limites de `token-policy.md` §3.
- **Verificação:** `wc -l AGENTS.md CLAUDE.md docs/agents/STATE.md .agents/roles/*.md` ≤ limites da §3.

### ENG-TOKEN-002 — Contexto em camadas
P1 · MEDIUM · revisão
- **Regra:** delegação leva o ID da tarefa, o handoff anterior e a base do diff; arquivos ENG-* e de
  papéis são carregados sob demanda (`token-policy.md` §2, §4).
- **Verificação:** Orchestrator; prompts de delegação citam arquivos em vez de colar conteúdo.

### ENG-TOKEN-003 — Consumo registrado com sua natureza
P1 · LOW · revisão
- **Regra:** o `runlog.md` marca tokens como `medido`, `estimado` ou `não medido` (GR-09).
- **Verificação:** Orchestrator ao registrar a participação.
