# ENG-OO — Polimorfismo e abstrações (mínimo)

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-OO-001 — Sem abstração prematura
P1 · MEDIUM · auto + revisão
- **Regra:** sem ABC ou `Protocol` com uma única implementação, herança de mais de um nível entre
  classes do projeto, factory abstrata, repositório genérico ou injeção de dependência complexa, salvo
  ADR (master prompt §5).
- **Exemplo:** conforme — funções `train_step(model, batch)`; violação — `BaseTrainer(ABC)` com uma
  subclasse.
- **Verificação:** `grep -rnE 'class \w+\((ABC|Protocol|Generic)' src` → cada ocorrência tem ≥ 2
  implementações ou ADR; Tech Lead Reviewer.

### ENG-OO-002 — Composição antes de herança
P2 · LOW · revisão
- **Regra:** preferir funções e composição; herdar de classes de bibliotecas (`nn.Module`, `Dataset`)
  é o caso normal.
- **Verificação:** Tech Lead Reviewer.
