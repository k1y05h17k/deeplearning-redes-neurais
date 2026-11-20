# deeplearning-redes-neurais

Engineering framework orientado a agentes para um projeto de Machine Learning / Deep Learning.

> **Status:** LEVEL 1 (Prototype). O problema de negócio, os dados e o modelo **ainda não foram definidos**.
> Este repositório contém a infraestrutura de engenharia, não uma aplicação pronta.

## Onde está cada coisa

| Assunto | Fonte de verdade |
|---|---|
| Instruções para agentes (Codex, Claude Code) | [`AGENTS.md`](AGENTS.md) |
| Papéis, pipeline e regras dos agentes | [`.agents/`](.agents/README.md) |
| Estado atual do trabalho | [`docs/agents/STATE.md`](docs/agents/STATE.md) |
| Decisões arquiteturais | [`docs/adr/`](docs/adr/) |
| Visão geral da arquitetura | [`docs/architecture/overview.md`](docs/architecture/overview.md) |

## Layout de dados

| Diretório | Conteúdo | Versionado? |
|---|---|---|
| `data/raw/` | Dados brutos, imutáveis | Não |
| `data/interim/` | Dados intermediários | Não |
| `data/processed/` | Dados prontos para treino | Não |
| `experiments/` | Um diretório imutável por execução | Não |
| `artifacts/` | Modelos e artefatos exportados | Não |

## Como executar

Pré-requisitos: Docker Engine + Docker Compose. Nada é instalado no host.

```bash
make ci      # build da imagem CPU + lint, typecheck, testes, secrets, audit
make shell   # shell no container de desenvolvimento
```

Detalhes dos perfis e alvos: [`docker/README.md`](docker/README.md).

## Retomar o trabalho

Abra o Claude Code ou o Codex na raiz do repositório e execute `/next` (Claude Code) ou `$next` (Codex).

## Rastreabilidade local

Gere o inventário SHA-256 de `data/raw` com `make data-manifest` e confira os dados com
`make data-verify`. O manifesto fica em `data/raw-manifest.json`, fora do Git. A criação falha
se o manifesto já existir. Use diretórios locais sob seu controle e mantenha `data/raw`
estável durante criação e verificação. Guarde o manifesto junto à versão correspondente dos dados.

Use `RunMetadata` e `record_run` no módulo `runs` para salvar a configuração resolvida sem
credenciais, o commit e o estado do código, os hashes dos dados, a seed, o dispositivo, o
tempo e as métricas de cada execução. O chamador fornece esses dados de procedência. Por
exemplo, use `experiments` como diretório de saída e um ID único por execução.

## Demonstração do framework

Na raiz do repositório, rode `make ci` para construir a imagem CPU e executar o gate de
qualidade. Em seguida, `make demo` roda um passo de treino com dados sintéticos em CPU.
O log JSON indica onde encontrar `experiments/demo-*/run.json`. Cada execução usa um ID
novo e a fixture é removida ao fim da execução.

O [handoff do framework](docs/agents/framework-handoff.md) reúne os resultados da validação,
as limitações e o procedimento de retomada.
