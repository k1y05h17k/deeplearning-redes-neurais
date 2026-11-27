# Docker

Ambiente canônico do projeto (ADR-0001). Nada é instalado no host além do Docker Engine.

## Perfis

| Perfil | Serviço | Imagem | Uso |
|---|---|---|---|
| `cpu` | `dev` | `docker/Dockerfile.cpu` → `deeplearning-redes-neurais:cpu` | Padrão: desenvolvimento, CI, fallback |
| `rocm` | `dev-rocm` | `docker/Dockerfile.rocm` → `deeplearning-redes-neurais:rocm` | GPU AMD, opcional (ADR-0003) |
| `lab` | `lab` | `docker/Dockerfile.cpu` (estágio `lab`) → `deeplearning-redes-neurais:lab` | JupyterLab local para explorar train/val (T-022a) |
| `notebook` | `lab` | mesma imagem do `lab` | Executa `notebooks/relatorio.ipynb` sem rede (`make notebook`, T-032) |

## Imagem ROCm

- Base oficial `rocm/tensorflow:rocm10.2-ubuntu24.04-py3.12-tf2.21` (ROCm 10.2.0, Python 3.12.3,
  TF `2.21.0-dev0+selfbuilt`, Keras `3.16.0.dev`), fixada por digest; **38,9 GB** descomprimida
  (ADR-0004). Na imagem, os pacotes se chamam `tensorflow_rocm` e `keras-nightly`.
- O projeto e as ferramentas de dev ficam num venv uv em `/opt/venv` com `--system-site-packages`.
  O `tensorflow` e o `keras` do `uv.lock` não são instalados (`--no-install-package`); as outras
  dependências do TF têm as mesmas versões da imagem. Os pacotes Python do Ubuntu sem uso e com
  vulnerabilidades (`python3-cryptography`, `-jwt`, `-oauthlib`, `-httplib2`) são removidos (T-016).
- **VRAM limitada:** a GPU também alimenta o monitor. Sem limite, o TF reserva quase toda a VRAM e
  a sessão gráfica cai (kernel: `Failed to pin framebuffer with error -12`). `GPU_MEMORY_LIMIT_MIB`
  (padrão 10240) limita o TF. Todo código que usa TF no perfil `rocm` chama
  `select_device()` (`device.py`) antes da primeira operação, mesmo para rodar na CPU.
- Acesso mínimo: `/dev/kfd`, `/dev/dri/renderD128` e `group_add` do GID `render` do host
  (`RENDER_GID` no `.env`; confira com `getent group render`). Sem `privileged`, `ipc: host`,
  `seccomp=unconfined` ou capabilities extras.
- Mesmo isolamento do perfil CPU (repositório somente leitura, `dev-rocm` sem rede).
- `make build-rocm`, `make gpu-check` (relatório JSON; exit 0 = GPU validada), `make shell-rocm`,
  `make audit-rocm` (pip-audit de todo o ambiente; pacotes AMD, o build dev do TF e pacotes do
  Ubuntu fora do PyPI aparecem como pulados; lista aceita no ADR-0004).
  Fora de `make check`/`make ci`.
- `renderD128` é o primeiro nó de renderização; em hosts com mais de uma GPU, confira
  `/dev/dri/by-path`.

## Imagem CPU

- Base `python:3.12-slim-trixie` (mesma versão de Python da imagem ROCm, ADR-0004) e binário do uv da imagem oficial `ghcr.io/astral-sh/uv`,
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
- `data-net` (imagem CPU, com rede): usado só por `make data-ingest` e monta `src/` (somente leitura)
  e `data/raw` (leitura e escrita); não vê `.env`, `.git`, `.claude/` nem `docs/`. Baixa o dataset
  numa revisão fixa, sem token, e confere tamanho e sha256 antes de publicar.
- `cap_drop: ALL`, `no-new-privileges`, sem `privileged`, sem portas, sem healthcheck (não há
  serviço persistente: containers são efêmeros, `run --rm`).
- `weights-net` (imagem CPU, com rede, T-023): usado só por `make weights-ingest`. Monta `src/` (somente
  leitura) e `artifacts/pretrained`; baixa os pesos ImageNet `notop` da ResNet50 de URL fixa, sem seguir
  redirecionamento, e só publica o arquivo se o tamanho e o sha256 baterem com os fixados no código. Se o
  arquivo já existe, só o verifica; se o diretório não for gravável, falha antes de baixar. Use
  `make weights-ingest`, não `docker compose run weights-net` direto: sem `artifacts/pretrained`, o Docker
  criaria a pasta no host como root (aconteceu na T-023).
- `lab` (JupyterLab, T-022a): só na rede `lab-internal` (`internal: true`, sem rota para fora). O host
  abre `http://172.30.88.10:8888`; nada é publicado nas interfaces do host e o container não tem
  internet nem DNS. Token novo a cada início, mostrado no log; terminais desativados. Monta `src/` e
  `reports/` (somente leitura), `notebooks/` (leitura e escrita) e `data/interim/explore` (somente
  leitura): uma amostra de imagens `color` de train e val criada por `make lab-data`. Não vê `data/raw`,
  imagens de teste, `.env`, `.git`, `.claude/`, `.agents/` nem `docs/`. `jupyterlab` e `matplotlib` ficam
  no grupo `lab`, fora das imagens `cpu` e `rocm`. Se a sub-rede `172.30.88.0/24` colidir com outra rede
  local, troque-a em `compose.yaml`. Antes de subir o Jupyter, o container confere a cópia contra o
  split versionado (caminho, split, `leaf_id`, rótulo e sha256 de cada imagem) e não sobe se divergir.
  Cuidados: (1) o container alcança o IP do host na ponte (`172.30.88.1`); com o lab ativo, não deixe
  serviços do host escutando em `0.0.0.0`. (2) O token aparece no terminal: não cole o log do `make lab`
  em issues nem no runlog. (3) O kernel executa código e `notebooks/` é gravável: confira
  `git status notebooks/` antes de commitar. (4) Use `make lab`, não `docker compose run lab` direto: sem
  `data/interim/explore`, o Docker criaria a pasta no host (como root); o `make lab` confere antes.
- `notebook` (T-032): imagem do `lab`, `network_mode: none`; monta só `src/` e `reports/` (somente leitura) e
  `notebooks/` (gravável, a cópia executada vai para `notebooks/executed/`, ignorada). Não vê `data/`,
  `experiments/`, `artifacts/`, `.env` nem `docs/`: o notebook só lê `reports/results/results.json` e o split. Limites próprios (1 CPU e 2 GiB por padrão; `NOTEBOOK_CPUS`, `NOTEBOOK_MEM_LIMIT`), para caber em máquinas com menos CPUs que o padrão de 12; `make notebook` roda com o UID/GID do host.
- Limites configuráveis via `.env` (`DEV_CPUS`, `DEV_MEM_LIMIT`, `DEV_SHM_SIZE`).
- O build não compila sdists de dependências (`--no-build`): só wheels do lock.
- Residual: `.env`, se existir, é legível nos serviços sem rede (`dev`); os serviços com rede não
  montam a raiz do repositório (o `data-net` monta só os dois caminhos acima).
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
| `make audit` | pip-audit nas dependências travadas, todos os grupos (inclui `lab`); rótulos locais (`+cpu`) são removidos para auditar a release pública equivalente |
| `make build-lab` / `make lab-data` / `make lab` | Imagem do JupyterLab; amostra de train/val em `data/interim/explore` (nunca teste); JupyterLab em `http://172.30.88.10:8888` |
| `make weights-ingest` | Baixa uma vez os pesos ImageNet da ResNet50 (~95 MB) para `artifacts/pretrained` pelo `weights-net`; fora do `make check` |
| `make train CONFIG=<yaml> RUN_ID=<id> [GATE_1=1] [SERVICE=dev]` | Treina uma configuração (T-024) no `dev-rocm` (padrão) ou no `dev` (CPU), sem rede; grava `experiments/<id>/` (`progress.json`, e `run.json` só se completo) e `artifacts/runs/<id>/model.keras`. O host informa o commit, se a árvore está limpa e o SO; fora do `make check` |
| `make data-ingest` | Baixa o PlantVillage (~2,2 GB) para `data/raw` pelo `data-net`; fora do `make check` |
| `make check` | Gate AUTO bloqueante: lint, typecheck, test, secrets, audit |
| `make ci` | `build` + `check` |

`make audit` falha com **qualquer** vulnerabilidade conhecida: o serviço consultado pelo
pip-audit não informa severidade. Exceções exigem `--ignore-vuln <ID>` com justificativa na tarefa.
