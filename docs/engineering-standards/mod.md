# ENG-MOD — Modularidade, reutilização e DRY

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-MOD-001 — Separação de responsabilidades
P0 · HIGH · revisão
- **Regra:** dados, processamento, treino, avaliação, configuração e artefatos ficam separados
  (master prompt §2.2): código em `src/`, configurações em `configs/`, dados em `data/`, resultados em
  `experiments/` e `artifacts/`.
- **Critérios:** nenhum dado, peso ou métrica versionado em `src/`; nenhum código em `data/` ou
  `experiments/`; notebooks não são importados por `src/`.
- **Verificação:** Tech Lead Reviewer sobre `git diff --stat main...HEAD`.

### ENG-MOD-002 — Uma fonte de verdade por conhecimento (DRY)
P1 · MEDIUM · revisão
- **Regra:** a mesma regra, constante ou lógica não aparece em dois lugares. Para documentação, ver
  ENG-DOC-001.
- **Motivação:** cópias divergem.
- **Critérios:** extrair função ao surgir a **terceira** repetição ou quando duas cópias já precisam
  mudar juntas; antes disso, duplicação pequena é aceitável (evita abstração prematura, ENG-OO-001).
- **Verificação:** Tech Lead Reviewer.

### ENG-MOD-003 — Dependências entre módulos em um só sentido
P1 · MEDIUM · auto + revisão
- **Regra:** `src/` não importa de `tests/` nem de `scripts/`; não há import circular.
- **Verificação:** `grep -rnE '^(from|import) (tests|scripts)\b' src` → vazio; `make test` (importa o
  pacote); Tech Lead para ciclos.

### ENG-MOD-004 — Dependência externa nova é justificada
P1 · HIGH · auto + revisão
- **Regra:** toda dependência nova tem uso concreto na tarefa (GR-10) e entra no `uv.lock`.
- **Critérios:** justificativa no handoff; lock atualizado no mesmo commit; Security Reviewer acionado
  (orchestrator §3).
- **Verificação:** `docker compose --profile cpu run --rm dev uv lock --check --offline` → EXIT=0;
  `make audit` → EXIT=0.
