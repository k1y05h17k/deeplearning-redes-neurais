# ENG-ARCH — Arquitetura de software

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-ARCH-001 — Decisão relevante tem ADR
P0 · HIGH · revisão
- **Regra:** mudança de estrutura, dependência central, contrato, privilégio de container ou
  ferramenta de qualidade tem ADR em `docs/adr/` (modelo `0000-template.md`) antes do merge, com
  alternativas consideradas e critério de revisão.
- **Verificação:** Software Architect redige; Tech Lead confere que o ADR existe e cobre o diff.

### ENG-ARCH-002 — Direção de dependências preservada
P1 · MEDIUM · revisão
- **Regra:** a camada de agentes e o código não dependem um do outro; configuração específica de
  ferramenta (`.claude/`) referencia `.agents/`, nunca o inverso (`docs/architecture/overview.md`).
- **Verificação:** Tech Lead Reviewer.

### ENG-ARCH-003 — Complexidade proporcional
P0 · HIGH · revisão
- **Regra:** corresponde a GR-10. Nenhum serviço persistente, banco, API, registry ou orquestrador
  sem requisito aprovado e ADR. Controles de LEVEL 2/3 não são antecipados.
- **Verificação:** Software Architect e Tech Lead Reviewer.

### ENG-ARCH-004 — Visão geral atual
P2 · LOW · revisão
- **Regra:** `docs/architecture/overview.md` reflete o estado dos componentes ao fim de cada lote.
- **Verificação:** Documentation Engineer.
