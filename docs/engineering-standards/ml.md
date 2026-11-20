# ENG-ML — Engenharia de Machine Learning

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Não há modelo do projeto no
LEVEL 1 atual; a T-011 cria um modelo sintético só para validar o framework.

### ENG-ML-001 — Testes de modelo
P0 · HIGH · pendente T-011
- **Regra:** todo modelo tem testes de shape de entrada e saída, dtype, valores finitos, forward,
  backward (quando treinável) e salvar/carregar com resultado igual.
- **Verificação:** `make test` executando `tests/ml` (criado na T-011); compatibilidade com GPU em
  testes marcados `gpu`.

### ENG-ML-002 — Hiperparâmetros na configuração
P0 · HIGH · revisão · pendente T-009
- **Regra:** hiperparâmetros, caminhos e seeds vêm de YAML validado (Pydantic), nunca de constantes
  no código de treino.
- **Exemplo:** conforme — `optim.Adam(params, lr=cfg.train.lr)`; violação — `lr=1e-3` no laço.
- **Verificação:** Tech Lead Reviewer; testes de configuração (T-009).

### ENG-ML-003 — Código independente de dispositivo
P0 · HIGH · revisão · pendente T-009
- **Regra:** nenhum `.cuda()` ou `"cuda"` fixo; o dispositivo vem de uma única função que escolhe ROCm
  quando disponível e CPU caso contrário.
- **Verificação:** `grep -rnE '\.cuda\(|"cuda' src` → só na função de seleção; testes da T-009.

### ENG-ML-004 — Avaliação definida antes do treino
P1 · HIGH · revisão
- **Gatilho:** problema de negócio e métrica aprovados.
- **Regra:** métrica, baseline e splits são definidos antes do treino; o split de teste não é usado
  para decisões de treino.
- **Verificação:** ML Architect.

### ENG-ML-005 — Model card
P2 · MEDIUM · revisão
- **Gatilho:** modelo usado fora de experimento ou compartilhado.
- **Regra:** model card com uso pretendido, dados, métricas, limitações e riscos (Responsible AI).
- **Verificação:** ML Architect e Documentation Engineer.
