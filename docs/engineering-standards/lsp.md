# ENG-LSP — Substituição de Liskov (mínimo)

Formato e padrões de exceção/evidência: [README](README.md) §1–2. **Gatilho:** segunda
implementação de um mesmo contrato no projeto. Até lá, não há regra a verificar.

### ENG-LSP-001 — Contrato explícito e testado
P1 · HIGH · revisão
- **Regra:** quando houver polimorfismo, o contrato documenta pré-condições, pós-condições e
  invariantes; um teste de contrato parametrizado roda contra todas as implementações; a necessidade
  fica registrada em ADR (master prompt §5).
- **Verificação:** `pytest` com o teste de contrato; Tech Lead Reviewer.
