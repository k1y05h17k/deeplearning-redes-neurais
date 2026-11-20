# ENG-SOLID — Princípios SOLID (mínimo)

Formato e padrões de exceção/evidência: [README](README.md) §1–2. No LEVEL 1, SOLID é critério de
revisão, não estrutura a construir. Abstrações: ENG-OO-001.

### ENG-SOLID-001 — Responsabilidade única por módulo
P1 · MEDIUM · revisão
- **Regra:** cada módulo de `src/` tem um motivo para mudar (ex.: `config.py` muda só quando o
  formato de configuração muda).
- **Verificação:** Tech Lead Reviewer.

### ENG-SOLID-002 — Inversão de dependência só quando necessária
P1 · MEDIUM · revisão
- **Regra:** passar dependências por parâmetro é suficiente; protocolos ou injeção só com duas
  implementações reais ou necessidade de teste que uma fixture não resolve.
- **Verificação:** Tech Lead Reviewer.
