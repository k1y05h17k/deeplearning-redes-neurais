# ENG-STATIC — Análise estática

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Lint e formatação: ENG-CODE-001.

### ENG-STATIC-001 — Tipagem estrita em `src/`
P0 · HIGH · auto
- **Regra:** `src/` passa no mypy com `strict = true`.
- **Verificação:** `make typecheck` → "Success: no issues found".

### ENG-STATIC-002 — Conjunto de regras estável
P1 · MEDIUM · revisão
- **Regra:** as regras ativas são as de `[tool.ruff.lint]` e `[tool.mypy]` do `pyproject.toml`.
  Desativar regra ou ampliar `per-file-ignores` exige justificativa na tarefa.
- **Verificação:** Tech Lead Reviewer em todo diff do `pyproject.toml`.

### ENG-STATIC-003 — Supressões específicas e justificadas
P1 · MEDIUM · auto + revisão
- **Regra:** `# noqa` e `# type: ignore` sempre com o código da regra e o motivo.
- **Exemplo:** conforme — `# noqa: S603  # argumentos fixos, sem entrada externa`; violação — `# noqa`.
- **Verificação:** `grep -rnE '# *(noqa|type: *ignore) *$' src tests scripts` → vazio; o mypy strict
  acusa `type: ignore` sem uso; Tech Lead julga o motivo.
