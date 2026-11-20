# Docker

Ambiente canônico do projeto (ADR-0001). Nada é instalado no host além do Docker Engine.

## Perfis

| Perfil | Serviço | Imagem | Uso |
|---|---|---|---|
| `cpu` | `dev` | `docker/Dockerfile.cpu` → `deeplearning-redes-neurais:cpu` | Padrão: desenvolvimento, CI, fallback |
| `rocm` | — | adicionado na T-007 (spike) | GPU AMD, opcional |

## Imagem CPU

- Base `python:3.14-slim-trixie` e binário do uv da imagem oficial `ghcr.io/astral-sh/uv`,
  ambos fixados por **digest** no topo do Dockerfile. Para atualizar, troque tag e digest juntos.
- Estágio `deps`: instala o ambiente travado (`uv.lock`) em `/opt/venv` (camada em cache).
- Estágio `dev`: pacote em modo editável, usuário `app` (UID/GID 1000, não root).
- Contexto de build mínimo (`.dockerignore`): `pyproject.toml`, `uv.lock`, `README.md`, `src/`.

## Execução (`compose.yaml`)

- O repositório é montado em `/work`. Código, configs, testes, `data/` e `experiments/` ficam
  nos diretórios do repositório; o ambiente virtual fica na imagem.
- `cap_drop: ALL`, `no-new-privileges`, sem `privileged`, sem portas, sem healthcheck (não há
  serviço persistente: containers são efêmeros, `run --rm`).
- Limites configuráveis via `.env` (`DEV_CPUS`, `DEV_MEM_LIMIT`, `DEV_SHM_SIZE`).

## Gates (`Makefile`)

| Alvo | O que faz |
|---|---|
| `make build` | Constrói a imagem CPU |
| `make lint` | `ruff check` + `ruff format --check` |
| `make typecheck` | `mypy` estrito em `src/` |
| `make test` | `pytest -m "not slow and not gpu"` |
| `make secrets` | gitleaks no **histórico Git** (alterações não commitadas não são varridas) |
| `make audit` | pip-audit nas dependências travadas; rótulos locais (`+cpu`) são removidos para auditar a release pública equivalente |
| `make check` | Gate AUTO bloqueante: lint, typecheck, test, secrets, audit |
| `make ci` | `build` + `check` |

`make audit` falha com **qualquer** vulnerabilidade conhecida: o serviço consultado pelo
pip-audit não informa severidade. Exceções exigem `--ignore-vuln <ID>` com justificativa na tarefa.
