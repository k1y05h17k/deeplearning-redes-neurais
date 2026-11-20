# ENG-DATA — Engenharia e qualidade de dados

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Não há dataset no LEVEL 1 atual;
regras com gatilho valem a partir do primeiro dataset.

### ENG-DATA-001 — `data/raw` imutável com manifesto de hashes
P0 · BLOCKER · pendente T-010
- **Regra:** arquivos em `data/raw` nunca são alterados nem sobrescritos (GR-11); cada um consta de um
  manifesto com caminho, tamanho e sha256.
- **Verificação:** `make data-verify` (criado na T-010) → manifesto confere com os arquivos.

### ENG-DATA-002 — Estágios separados
P0 · HIGH · revisão
- **Regra:** `data/raw` (origem), `data/interim` (intermediário), `data/processed` (pronto para treino).
  O código de processamento fica em `src/` e grava apenas em `interim` ou `processed`.
- **Verificação:** Tech Lead Reviewer; Data Engineer.

### ENG-DATA-003 — Dados fora do Git
P0 · HIGH · auto
- **Regra:** conteúdo de `data/`, `experiments/` e `artifacts/` não é versionado; só `.gitkeep` e,
  se a T-010 decidir, manifestos.
- **Verificação:** `git ls-files data experiments artifacts` → apenas `.gitkeep` (e manifestos previstos).

### ENG-DATA-004 — Contrato e testes de dados
P1 · HIGH · revisão
- **Gatilho:** primeiro dataset aprovado.
- **Regra:** cada dataset tem contrato (schema, tipos, faixas, origem, licença) e testes de schema,
  valores inválidos, duplicados, distribuição inesperada e ausência de vazamento entre splits.
- **Verificação:** Data Engineer e QA Engineer; testes em `tests/`.

### ENG-DATA-005 — Linhagem
P1 · MEDIUM · pendente T-010
- **Regra:** todo artefato derivado registra os hashes das entradas e o commit do código que o gerou.
- **Verificação:** conteúdo do registro do run (ENG-EXP-002).

### ENG-DATA-006 — Sem dados pessoais ou sensíveis no LEVEL 1
P0 · BLOCKER · revisão
- **Regra:** dados pessoais ou sensíveis não entram no projeto sem decisão explícita do usuário. Se
  entrarem, ativa-se o ENG-GOV completo e reavalia-se o nível (ADR-0001, critério de revisão c).
- **Verificação:** Security Reviewer em toda tarefa que introduz dados.
