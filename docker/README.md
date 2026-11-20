# Docker

Ambiente canônico do projeto (ADR-0001). Nada é instalado no host além do Docker Engine.

## Perfis

| Perfil | Serviço | Imagem | Uso |
|---|---|---|---|
| `cpu` | `dev` | `docker/Dockerfile.cpu` → `deeplearning-redes-neurais:cpu` | Padrão: desenvolvimento, CI, fallback |
| `rocm` | `dev-rocm` | `docker/Dockerfile.rocm` → `deeplearning-redes-neurais:rocm` | GPU AMD, opcional (ADR-0003) |

## Imagem ROCm

- Base oficial `rocm/pytorch` (ROCm 10.2.0, Ubuntu 26.04, Python 3.14, torch 2.15.0), fixada por
  digest; **~40 GB**. torch vem da imagem; o resto do `uv.lock` é instalado num venv com
  `--system-site-packages` (`--no-install-package torch`).
- Acesso mínimo: `/dev/kfd`, `/dev/dri/renderD128` e `group_add` do GID `render` do host
  (`RENDER_GID` no `.env`; confira com `getent group render`). Sem `privileged`, `ipc: host`,
  `seccomp=unconfined` ou capabilities extras.
- Mesmo isolamento do perfil CPU (repositório somente leitura, `dev-rocm` sem rede).
- `make build-rocm`, `make gpu-check` (relatório JSON; exit 0 = GPU validada), `make shell-rocm`,
  `make audit-rocm` (pip-audit de todo o ambiente; pacotes AMD fora do PyPI aparecem como
  pulados — ADR-0003). Fora de `make check`/`make ci`.
- `renderD128` é o primeiro nó de renderização; em hosts com mais de uma GPU, confira
  `/dev/dri/by-path`.

## Imagem CPU

- Base `python:3.14-slim-trixie` e binário do uv da imagem oficial `ghcr.io/astral-sh/uv`,
  ambos fixados por **digest** no topo do Dockerfile. Para atualizar, troque tag e digest juntos.
- Estágio `deps`: instala o ambiente travado (`uv.lock`) em `/opt/venv` (camada em cache).
- Estágio `dev`: pacote em modo editável, usuário `app` (UID/GID 1000, não root).
- Contexto de build mínimo (`.dockerignore`): `pyproject.toml`, `uv.lock`, `README.md`, `src/`.

## Execução (`compose.yaml`)

- O repositório é montado em `/work` **somente leitura**; só `src/`, `tests/`, `data/`,
  `experiments/` e `artifacts/` são graváveis. Assim, código executado no container não consegue
  reescrever o que o host executa (`.git/hooks`, `Makefile`, `compose.yaml`, `docker/`,
  `.claude/`, `.agents/`). O ambiente virtual fica na imagem; caches de ferramentas em `/tmp`.
- Rede: o serviço `dev` roda com `network_mode: none` (lint, typecheck, testes, shell); o
  serviço `dev-net` tem rede, monta **só** `pyproject.toml` e `uv.lock` (somente leitura) e é usado
  só por `make audit`. O gitleaks roda com `--network none`.
- `cap_drop: ALL`, `no-new-privileges`, sem `privileged`, sem portas, sem healthcheck (não há
  serviço persistente: containers são efêmeros, `run --rm`).
- Limites configuráveis via `.env` (`DEV_CPUS`, `DEV_MEM_LIMIT`, `DEV_SHM_SIZE`).
- O build não compila sdists de dependências (`--no-build`): só wheels do lock.
- Residual: `.env`, se existir, é legível nos serviços sem rede (`dev`); os serviços com rede não
  montam o repositório.
- `make audit` falha se a lista de dependências exportada estiver vazia ou se a exportação falhar
  (sem falso verde).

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
