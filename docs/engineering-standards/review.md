# ENG-REVIEW — Code review

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Procedimento: `.agents/pipeline.md`
§6 e `.agents/roles/tech-lead-reviewer.md`.

### ENG-REVIEW-001 — Revisão independente antes do merge
P0 · BLOCKER · revisão
- **Regra:** toda tarefa tem veredicto do Tech Lead Reviewer, que não é o executor e não se baseia
  só na autoavaliação dele. `APPROVED` só vem do Tech Lead (execution-contracts §3).
- **Verificação:** handoff do Tech Lead com `STATUS: APPROVED` no arquivo da tarefa antes do merge gate.

### ENG-REVIEW-002 — Revisores com contexto mínimo e integridade verificada
P0 · HIGH · revisão
- **Regra:** o revisor recebe a tarefa, o diff e os handoffs (L1), não o histórico do executor. A
  checagem de integridade de `pipeline.md` §6 roda antes e depois de cada revisor.
- **Verificação:** saídas da checagem iguais antes e depois, registradas pelo Orchestrator.

### ENG-REVIEW-003 — Achados acionáveis
P1 · MEDIUM · revisão
- **Regra:** cada achado tem arquivo, motivo, severidade (README §2) e, quando aplicável, o ID ENG-*
  violado.
- **Verificação:** Orchestrator rejeita `CHANGES_REQUESTED` sem esses campos.

### ENG-REVIEW-004 — Revisores especializados conforme o risco
P0 · HIGH · revisão
- **Regra:** Security Reviewer e QA Engineer são acionados segundo a matriz de `orchestrator.md` §3.
- **Verificação:** coluna "Papéis acionados" da tarefa confere com a matriz.
