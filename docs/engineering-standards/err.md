# ENG-ERR — Tratamento de erros

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-ERR-001 — Exceções nunca são silenciadas
P0 · HIGH · auto + revisão
- **Regra:** sem `except:` nu, sem `except ...: pass` e sem `continue` que esconda falha.
- **Critérios:** ruff `E722`, `S110`, `S112` limpos; `except Exception` só na borda do programa
  (ex.: `main()` de script), registrando o erro e saindo com código ≠ 0.
- **Exemplo:** conforme — `except FileNotFoundError as err: raise ConfigError(...) from err`;
  violação — `try: load() except Exception: pass`.
- **Verificação:** `make lint`; Tech Lead Reviewer para `except Exception`.

### ENG-ERR-002 — Validação na fronteira, falha cedo
P0 · HIGH · revisão · pendente T-009
- **Regra:** configuração, arquivos e argumentos externos são validados ao entrar (Pydantic para
  configuração) e geram erro com mensagem acionável: o que falhou, onde e o valor esperado.
- **Verificação:** testes com `pytest.raises` para entradas inválidas (criados na T-009).

### ENG-ERR-003 — Exceções específicas e com causa
P1 · MEDIUM · auto
- **Regra:** levantar o tipo mais específico possível e encadear a causa ao re-levantar.
- **Critérios:** ruff `B904` (`raise ... from err` dentro de `except`) limpo.
- **Verificação:** `make lint`.

### ENG-ERR-004 — Mensagens de erro não vazam segredos
P0 · BLOCKER · revisão
- **Regra:** mensagens e tracebacks não incluem tokens, senhas, conteúdo de `.env` nem dados
  sensíveis (GR-05).
- **Verificação:** Security Reviewer quando a tarefa toca configuração ou credenciais.
