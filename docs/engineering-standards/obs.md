# ENG-OBS — Observabilidade (leve)

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Três camadas (master prompt §15):
aplicação, deep learning e agentes.

### ENG-OBS-001 — Logs estruturados com identificador de execução
P1 · MEDIUM · pendente T-009
- **Regra:** `src/` registra eventos com `logging` em JSON, com `run_id` quando houver run e nível
  controlado por `LOG_LEVEL`. Sem `print` em `src/`.
- **Verificação:** teste do formato do log (T-009); `grep -rn 'print(' src` → vazio.

### ENG-OBS-002 — Logs sem segredos, dados sensíveis ou prompts completos
P0 · BLOCKER · revisão
- **Regra:** corresponde a GR-05 e ao master prompt §15.
- **Verificação:** Security Reviewer.

### ENG-OBS-003 — Métricas e recursos por run
P1 · MEDIUM · pendente T-010
- **Regra:** métricas de treino e validação, duração e dispositivo ficam no diretório do run.
- **Verificação:** teste do registro do run (T-010).

### ENG-OBS-004 — Observabilidade dos agentes
P1 · LOW · revisão
- **Regra:** cada participação de papel tem linha no `runlog.md` (execution-contracts §5).
- **Verificação:** Orchestrator.
