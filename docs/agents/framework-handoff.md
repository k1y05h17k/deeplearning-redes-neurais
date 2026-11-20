# Handoff do engineering framework

O framework LEVEL 1 reúne a pipeline de engenharia, o ambiente de execução local e o
núcleo reutilizável. O catálogo de domínios mantém os controles condicionais vinculados
aos requisitos que os ativam. Os ADRs e o catálogo são as fontes das decisões de arquitetura
e das regras verificáveis.

| Área | Estrutura entregue |
|---|---|
| Agentes e governança | `.agents/`, pontos de entrada `AGENTS.md` e `CLAUDE.md`, adaptadores, contratos e registros em `docs/agents/` |
| Arquitetura | ADRs, visão geral, débito técnico e padrões em `docs/engineering-standards/` |
| Ambiente | `docker/`, `compose.yaml`, `Makefile`, `pyproject.toml` e `uv.lock` |
| Núcleo Python | Carregamento YAML, seeds, logs JSON, seleção de dispositivo, registros de execução e manifesto em `src/deeplearning_redes_neurais/` |
| Validação | `tests/unit/`, `tests/ml/`, `scripts/validate_framework.py` e [protocolo de avaliação](agent-evaluation.md) |

## Execução

1. Rode `make ci` para construir a imagem CPU e auditar o ambiente.
2. Rode `make demo` para validar o caminho sintético em CPU. O log indica o registro
   `experiments/demo-*/run.json` com configuração, procedência, hash dos dados e métrica.
3. Para verificar o perfil AMD, rode `make gpu-check` e
   `docker compose --profile rocm run --rm dev-rocm pytest -m gpu tests/ml`.
4. Com dados aprovados em `data/raw`, use `make data-manifest` e `make data-verify`.

## Evidências da validação

- `make ci` construiu a imagem CPU e passou com 25 testes. Ruff, mypy, Gitleaks e pip-audit
  também passaram. O PyTorch CPU emitiu aviso de NumPy ausente.
- O teste ROCm marcado executou na GPU e passou no perfil AMD.
- `make demo` gravou logs JSON e um registro com seed, configuração, procedência, hash,
  versões, dispositivo e métrica. A duração observada da demonstração foi de 0,681 s.
- O gate negativo parou no pytest em uma cópia temporária. As seis decisões de avaliação
  tiveram exercício de mesa documentado.
- Em contexto Codex separado, a aplicação da skill canônica recuperou o estado com cinco
  verificações OK e manteve o Git intacto. O L0 documentado tinha 8.518 bytes, cerca de
  2.130 tokens estimados pela política. O orçamento real de tokens da sessão ficou sem medição.

Os comandos, resultados e handoffs estão registrados na [T-013](tasks/T-013.md).

## Retomada

Abra o Codex ou o Claude Code na raiz do repositório. Use a skill `$next` no Codex ou
`/next` no Claude Code. A skill confere o estado, o backlog, a tarefa e o Git e apresenta
a próxima ação. O [estado](STATE.md) indica o gate humano pendente ou a próxima tarefa
autorizada. A demonstração e seus handoffs ficam registrados na [T-013](tasks/T-013.md).

## Limitações e decisões futuras

- O teste de ML usa modelo linear e dados sintéticos. Requisitos de negócio, dados, métrica
  de sucesso, baseline e implantação dependem de discovery próprio.
- A execução ROCm depende das versões e dos dispositivos descritos no ADR-0003. A auditoria
  parcial de ROCm e os demais residuais LEVEL 1 estão registrados no estado e no débito técnico.
- Os experimentos ficam locais. Os hashes verificam o conteúdo de um diretório de dados
  estável. Operações em GPU podem ter limites de determinismo.
- As métricas da pipeline dependem da cobertura dos registros. Tokens sem telemetria
  ficam como não medidos. A verificação manual da descoberta da skill no Codex CLI
  permanece registrada no estado.
