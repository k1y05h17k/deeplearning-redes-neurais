# ENG-REQ — Requisitos e prevenção de ambiguidades

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Gatilho de uso: existência de
`docs/requirements/` (criado pelo Product Owner quando houver problema de negócio).

### ENG-REQ-001 — Nenhum requisito inventado
P0 · BLOCKER · revisão
- **Regra:** corresponde a GR-04. Todo requisito registra origem (usuário e data) e status.
- **Verificação:** Tech Lead Reviewer confere a origem de cada requisito citado pela tarefa.

### ENG-REQ-002 — Requisito verificável
P0 · HIGH · revisão
- **Regra:** todo requisito tem critério de aceite observável (comando, métrica com valor, artefato).
  Termos vagos ("rápido", "bom", "robusto") sem número ou referência são ambiguidade.
- **Critérios:** ambiguidade vira pergunta em `BLOCKERS`, uma por vez quando bloqueante.
- **Exemplo:** conforme — "acurácia ≥ X no split de teste definido em Y" (com X e Y dados pelo
  usuário); violação — "o modelo deve ser preciso".
- **Verificação:** Product Owner na elaboração; Tech Lead na revisão.

### ENG-REQ-003 — Requisito classificado
P1 · LOW · revisão
- **Regra:** cada requisito tem nível P0–P3 e o LEVEL do projeto em que passa a valer.
- **Verificação:** Product Owner.
