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
