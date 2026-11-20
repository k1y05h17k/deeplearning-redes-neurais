# ENG-DOC — Documentação

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-DOC-001 — Uma fonte de verdade por assunto
P0 · HIGH · revisão
- **Regra:** cada assunto tem um único documento normativo; os demais apenas referenciam.
- **Critérios:** mapa de fontes do papel Documentation Engineer (`.agents/roles/documentation-engineer.md`):
  regras de engenharia → este catálogo; regras de agentes → `.agents/global-rules.md`; decisões →
  `docs/adr/`; estado → `docs/agents/STATE.md`; processo → `.agents/`; como executar → `README.md`.
- **Exemplo:** violação — copiar a tabela de severidades deste catálogo num arquivo de papel.
- **Verificação:** Tech Lead Reviewer (item "duplicação de regras/documentação").

### ENG-DOC-002 — Só documentar o que existe e foi verificado
P0 · HIGH · revisão
- **Regra:** documentação descreve comportamento implementado e verificado; o planejado é marcado
  como tal (ex.: "pendente T-NNN"). Corresponde a GR-08.
- **Verificação:** Tech Lead Reviewer confronta a documentação com o diff e com o campo `TESTS`.

### ENG-DOC-003 — Documentação atualizada na mesma tarefa
P1 · MEDIUM · revisão
- **Regra:** mudança de comando, estrutura ou decisão atualiza `README.md`, `AGENTS.md` ou o ADR
  afetado na mesma branch; links internos dos arquivos tocados continuam válidos.
- **Verificação:** Documentation Engineer com `grep -rl <caminho-alterado> docs/ README.md AGENTS.md .agents/`.

### ENG-DOC-004 — Docstrings em módulos e funções públicas
P1 · LOW · revisão
- **Regra:** módulos e funções públicas de `src/` têm docstring curta com propósito, parâmetros não
  óbvios e exceções levantadas.
- **Verificação:** Tech Lead Reviewer (o conjunto de regras `D` do ruff não está ativado no LEVEL 1).
