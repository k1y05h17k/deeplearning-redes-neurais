# ENG-CONTAINER — Docker e ambientes reproduzíveis

Formato e padrões de exceção/evidência: [README](README.md) §1–2. Detalhes: `docker/README.md`,
ADR-0001, ADR-0003. Privilégios: ENG-SEC-002.

### ENG-CONTAINER-001 — Docker é o ambiente canônico
P0 · HIGH · revisão
- **Regra:** lint, testes, auditoria e execução rodam no container; nada é instalado no host (GR-03).
- **Verificação:** alvos do `Makefile` usam `docker compose run` ou `docker run`; Tech Lead Reviewer.

### ENG-CONTAINER-002 — Imagens e dependências fixadas
P0 · HIGH · auto
- **Regra:** toda imagem base é fixada por digest; dependências Python vêm do `uv.lock` com
  `--frozen`.
- **Verificação:** `grep -E '^ARG [A-Z_]*IMAGE=' docker/Dockerfile.* | grep -v '@sha256:'` → vazio;
  `docker compose --profile cpu run --rm dev uv lock --check --offline` → EXIT=0.

### ENG-CONTAINER-003 — Perfil CPU sempre funcional
P0 · HIGH · auto
- **Regra:** o perfil `cpu` é o padrão e o gate roda nele; nenhum código exige GPU para passar.
- **Verificação:** `make ci` → EXIT=0.

### ENG-CONTAINER-004 — Workspace isolado
P0 · HIGH · auto + revisão
- **Regra:** o repositório é montado somente leitura; só `src`, `tests`, `data`, `experiments` e
  `artifacts` são graváveis. Serviços de desenvolvimento rodam sem rede; os serviços com rede
  (auditoria) não montam o repositório, só os manifestos.
- **Verificação:** `docker compose --profile cpu --profile rocm config` (montagens e `network_mode`);
  Security Reviewer em toda mudança do `compose.yaml`.

### ENG-CONTAINER-005 — Sem CUDA ou NVIDIA para a GPU AMD
P0 · HIGH · auto
- **Regra:** nenhum pacote NVIDIA, CUDA ou Triton para CUDA no lock; GPU AMD só via ROCm no perfil
  `rocm`.
- **Verificação:** `grep -E '^name = "(nvidia|triton)' uv.lock` → vazio; `make gpu-check` →
  `"ok": true` com `hip` preenchido (perfil `rocm`, fora do gate).
