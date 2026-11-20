# ENG-CI — Integração contínua (local)

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Não há remoto Git no LEVEL 1:
CI remota (GitHub Actions) fica inativa até existir remoto aprovado (ADR-0001).

### ENG-CI-001 — `make check` é o gate AUTO bloqueante
P0 · BLOCKER · auto
- **Regra:** nenhuma tarefa segue para QA ou revisão com `make check` falhando (`pipeline.md` §2).
- **Critérios:** `check` = `lint` + `typecheck` + `test` + `secrets` + `audit`.
- **Verificação:** `make check` → EXIT=0, registrado no handoff do executor.

### ENG-CI-002 — Reprodução em clone limpo
P1 · HIGH · auto
- **Regra:** antes do merge de tarefa que altera código ou ambiente, o QA roda `make ci` num clone
  limpo da branch.
- **Verificação:** `git clone --branch <branch> <repo> <dir-temporário> && make -C <dir-temporário> ci` → EXIT=0.

### ENG-CI-003 — Execuções GPU e lentas fora do gate
P1 · MEDIUM · revisão
- **Regra:** testes `gpu`/`slow` e `make gpu-check` rodam manualmente, com o resultado registrado na
  tarefa; nunca bloqueiam o gate do perfil CPU.
- **Verificação:** QA Engineer.
