# Handoff — formato obrigatório

Curto, verificável e suficiente para o próximo papel. Não copie o histórico da sessão.
Anexe ao final do arquivo da tarefa (`docs/agents/tasks/T-NNN.md`), na seção `## Handoffs`.

```text
TASK_ID:      T-NNN
AGENT:        <papel>  (ferramenta: claude-code | codex | humano)
STATUS:       DONE | CHANGES_REQUESTED | BLOCKED | APPROVED
SUMMARY:      <1–3 linhas: o que foi feito ou concluído>
FILES_CHANGED:<caminhos, ou "nenhum">
DECISIONS:    <decisões tomadas + motivo; referência a ADR se houver>
TESTS:        <comando → resultado observado; "não executado" se for o caso>
RISKS:        <riscos novos ou "nenhum">
BLOCKERS:     <o que impede avançar, ou "nenhum">
NEXT_AGENT:   <papel>
NEXT_ACTION:  <ação concreta e verificável>
```

Regras:
- `TESTS` só registra o que foi executado nesta sessão (GR-08).
- `STATUS: APPROVED` é exclusivo do Tech Lead Reviewer.
- Valores de tokens/tempo, quando houver, vão para `docs/agents/runlog.md`, marcados como
  `medido` ou `estimado`.
