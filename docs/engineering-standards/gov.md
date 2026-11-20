# ENG-GOV — Governança e rastreabilidade (mínimo)

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

**Inativos no LEVEL 1** (gatilho: LEVEL 3 ou dados sensíveis, ENG-DATA-006): auditoria formal,
controle de acesso a dados, política de retenção, recuperação, processo formal de release.

### ENG-GOV-001 — Commits rastreáveis até a tarefa
P1 · MEDIUM · auto
- **Regra:** mensagem no formato `tipo(T-NNN): resumo` ou `chore(state): ...` (AGENTS.md §7).
- **Verificação:** `git log --format=%s main | grep -vE '^[a-z]+\((T-[0-9]{3}[a-z]?|state)\): '` → vazio.

### ENG-GOV-002 — Decisões e riscos aceitos registrados
P0 · HIGH · revisão
- **Regra:** toda decisão do usuário (gate, risco aceito, desvio de plano) tem data, escopo e texto
  da aprovação no `STATE.md`; riscos aceitos também no ADR correspondente.
- **Verificação:** `/next` e Tech Lead Reviewer.

### ENG-GOV-003 — Ações de impacto exigem autorização
P0 · BLOCKER · revisão
- **Regra:** corresponde a GR-03 (operações destrutivas, publicação, envio externo, infraestrutura).
- **Verificação:** regras `deny`/`ask` de `.claude/settings.json` (ENG-SEC-007); registro do ok.
