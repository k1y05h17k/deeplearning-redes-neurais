# ENG-CODE — Clareza, legibilidade e organização

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-CODE-001 — Código passa em lint e formatação
P0 · HIGH · auto
- **Regra:** todo arquivo Python segue as regras de `[tool.ruff]` do `pyproject.toml` e a formatação do `ruff format`.
- **Motivação:** estilo uniforme reduz ruído na revisão e captura erros comuns (imports, variáveis sem uso).
- **Critérios:** `ruff check` sem erros; `ruff format --check` sem arquivos a reformatar.
- **Verificação:** `make lint` → EXIT=0.

### ENG-CODE-002 — Funções pequenas com um propósito
P1 · MEDIUM · revisão
- **Regra:** cada função faz uma coisa nomeável; nomes descrevem o que é retornado ou feito.
- **Motivação:** funções coesas são testáveis isoladamente (ENG-TEST-002).
- **Critérios:** o nome não precisa de "e" para descrever a função; parâmetros booleanos que mudam o
  comportamento inteiro indicam duas funções; abreviações só se forem do domínio (`lr`, `bs`).
- **Exemplo:** conforme — `load_config(path) -> Config`; violação — `process(data, flag=True)` que
  lê, transforma e grava conforme `flag`.
- **Verificação:** Tech Lead Reviewer sobre o diff.

### ENG-CODE-003 — Explícito em vez de implícito
P1 · MEDIUM · revisão
- **Regra:** sem efeitos colaterais no import (I/O, seed global, leitura de ambiente) e sem estado
  global mutável; dependências chegam por parâmetro.
- **Motivação:** import previsível e testes independentes de ordem.
- **Critérios:** código de módulo só define constantes, funções e classes; configuração é lida por
  função chamada explicitamente.
- **Exemplo:** conforme — `set_seed(cfg.seed)` chamado no início do run; violação — `torch.manual_seed(0)`
  no topo de um módulo.
- **Verificação:** Tech Lead Reviewer; `make test` importa o pacote sem efeitos.

### ENG-CODE-004 — Sem código morto ou comentado
P2 · LOW · auto + revisão
- **Regra:** não versionar código comentado, funções sem chamada nem imports sem uso.
- **Critérios:** ruff `F401`/`F841` limpos; blocos comentados removidos (o Git guarda o histórico).
- **Verificação:** `make lint`; Tech Lead Reviewer para blocos comentados.
