# ENG-DEBT — Débito técnico

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Registro:
[`docs/architecture/tech-debt.md`](../architecture/tech-debt.md).

### ENG-DEBT-001 — Débito registrado com critério de resolução
P1 · MEDIUM · revisão
- **Regra:** todo débito aceito (achado MEDIUM não corrigido, residual de risco, atalho consciente)
  entra no registro com: problema, impacto, risco, custo de manutenção, prioridade, recomendação e
  critério de resolução (master prompt §18).
- **Verificação:** Tech Lead confere que achados aceitos na revisão aparecem no registro.

### ENG-DEBT-002 — Sem refatoração fora da tarefa
P0 · HIGH · auto + revisão
- **Regra:** refatoração ampla não relacionada à tarefa é proibida (GR-01, GR-14); problema visto
  fora do escopo vira item do registro.
- **Verificação:** `git diff --name-only main...HEAD` contido nos "Arquivos permitidos" da tarefa.

### ENG-DEBT-003 — Revisão periódica de regras e débitos
P2 · LOW · revisão
- **Regra:** no fim de cada lote, o Orchestrator revisa o registro e propõe revogar regras ENG-* cujo
  custo não traz benefício mensurável (README §4).
- **Verificação:** item no relatório de fim de lote.
