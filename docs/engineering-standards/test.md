# ENG-TEST — Testes automatizados

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Testes de modelo: ENG-ML-001.
Testes de dados: ENG-DATA-004.

### ENG-TEST-001 — Testes determinísticos para transformações de dados
P0 · HIGH · auto
- **Regra:** transformações determinísticas produzem resultados equivalentes para entradas e
  configurações equivalentes.
- **Critérios:** teste unitário; massa de dados controlada; resultado esperado explícito; sem
  dependência não declarada de estado externo.
- **Verificação:** `make test` → EXIT=0.
- **Exceções:** somente com justificativa documentada.
- **Evidência:** resultado de `make check` no handoff.

### ENG-TEST-002 — Código novo vem com teste; bug corrigido ganha teste de regressão
P0 · HIGH · auto + revisão
- **Regra:** toda função pública nova em `src/` tem teste em `tests/unit` ou `tests/ml`; toda correção
  de bug inclui um teste que falhava antes.
- **Verificação:** `make test`; QA Engineer confirma que o teste cobre o critério de aceite.

### ENG-TEST-003 — Testes do gate são pequenos, offline e sem GPU
P0 · HIGH · auto
- **Regra:** `make test` usa dados pequenos ou sintéticos, roda sem rede e sem GPU. Testes que exigem
  GPU ou são lentos levam os marcadores `gpu` ou `slow`.
- **Critérios:** marcadores declarados no `pyproject.toml` (`--strict-markers` rejeita marcador
  desconhecido); o serviço `dev` roda com `network_mode: none`.
- **Verificação:** `make test` → EXIT=0 (executa `pytest -m "not slow and not gpu"` sem rede).

### ENG-TEST-004 — Testes independentes de ordem e de estado externo
P1 · MEDIUM · revisão
- **Regra:** cada teste cria o próprio estado (`tmp_path`, seed fixa) e não depende de outro teste,
  do diretório de trabalho nem de arquivos fora do repositório.
- **Exemplo:** conforme — `run_dir = tmp_path / "run"`; violação — teste que grava em `experiments/`.
- **Verificação:** QA Engineer; o repositório é montado somente leitura no container, o que faz
  falhar testes que gravam fora dos diretórios graváveis.

### ENG-TEST-005 — Cobertura medida, sem limiar no LEVEL 1
P2 · LOW · auto
- **Regra:** a cobertura pode ser consultada a qualquer momento; um limiar mínimo só será definido no
  LEVEL 2, com base em medição.
- **Verificação:** `docker compose --profile cpu run --rm dev pytest --cov=deeplearning_redes_neurais`.
