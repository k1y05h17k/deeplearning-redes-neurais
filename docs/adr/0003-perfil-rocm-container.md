# ADR-0003 — Perfil ROCm em container com acesso mínimo à GPU

| Campo | Valor |
|---|---|
| Status | Aceito (spike T-007 bem-sucedido) |
| Data | 2026-11-20 |
| Decisores | Usuário (Lote 2); ML Architect, MLOps Engineer, Security Reviewer |
| Tarefa | T-007 |

## Contexto

- Host: Ubuntu 26.04.1, kernel 7.0.0-44, driver `amdgpu` in-tree, RX 9060 XT (gfx1200), sem ROCm
  no host. ROCm 10.2.0 suporta oficialmente essa combinação (ADR-0001, fontes).
- A documentação da AMD sugere `--device=/dev/dri` inteiro, `--group-add video`, `--ipc=host`,
  `--security-opt seccomp=unconfined` e `--cap-add=SYS_PTRACE`. GR-07 exige acesso mínimo.

## Decisão

- Imagem base: `rocm/pytorch:rocm10.2.0_ubuntu26.04_py3.14_pytorch_release_2.15.0`
  `@sha256:968ac665057dc6c7d48957ce3198dbacd156a960e27f932641498c9de786c102` (39,6 GB).
- torch vem da imagem (`2.15.0+rocm10.2.0`); o ambiente do projeto é um venv com
  `--system-site-packages` e `uv sync --frozen --no-install-package torch`.
- Acesso à GPU: somente `/dev/kfd` e `/dev/dri/renderD128`, mais `group_add` do GID `render` do
  host (`RENDER_GID`, padrão 991). Usuário UID 1000, `cap_drop: ALL`, `no-new-privileges`.
- **Não usados:** `privileged`, `/dev/dri` inteiro, grupo `video`, `ipc: host`,
  `seccomp=unconfined`, `SYS_PTRACE` — nenhum foi necessário para o teste.
- O perfil é opcional e fica fora de `make check`/`make ci`; validação via `make gpu-check`.
- Mesmo isolamento do perfil CPU: repositório somente leitura com overlays graváveis e
  `network_mode: none` em `dev-rocm`. Um serviço `dev-rocm-net` (sem dispositivos de GPU, com rede)
  existe só para `make audit-rocm`.
- `make audit-rocm` audita todos os pacotes Python visíveis no ambiente ROCm (imagem + venv).

## Evidências (2026-11-20)

- `make gpu-check` → `ok: true`: torch `2.15.0+rocm10.2.0`, HIP `7.17.26434`, `cuda_build: null`,
  1 dispositivo "AMD Radeon RX 9060 XT", `gfx1200`, 15,92 GiB; matmul 2048×2048 com resultado em
  `cuda:0`, 48 MiB alocados na GPU, valores finitos, diferença máxima vs. CPU 5,49e-4
  (atol 1e-2, rtol 1e-3).
- Controle negativo: mesmos dispositivos **sem** o GID `render` → `torch.cuda.is_available() = False`.
- Após o endurecimento (repo somente leitura, sem rede): `make gpu-check` → `ok: true` (mesmos valores).
- `make audit-rocm` → 158 pacotes; 75 auditados sem vulnerabilidade conhecida; 83 pulados por não
  estarem no PyPI (`rocm-sdk-*`, `amd-torch-device-*`, `amd-torchvision-device-*`, `rocm`, `apex`).
- No container: `uid=1000`, `CapEff 0000000000000000`, `NoNewPrivs 1`; dispositivos com grupo 991.

## Alternativas consideradas

| Alternativa | Motivo da rejeição |
|---|---|
| Flags recomendadas pela AMD (`privileged`-like) | Desnecessárias no teste; ampliam a superfície (GR-07) |
| ROCm instalado no host | Altera o host (GR-03); ADR-0001 |
| Imagem `rocm10.1.0` | Fallback, se a 10.2.0 apresentar problema |

## Consequências

- Positivas: GPU utilizável com privilégio mínimo; perfil CPU intacto como padrão.
- Negativas: imagem base de 39,6 GB (estimativa anterior: 15–25 GB); Python 3.14.4 na imagem
  ROCm vs. 3.14.10 no perfil CPU (mesma versão menor, patch diferente); torch do perfil ROCm não
  é governado pelo `uv.lock` (versão registrada aqui e, no futuro, em cada run).
- **Risco residual aceito no LEVEL 1:** os 83 pacotes da AMD fora do PyPI e os pacotes do sistema
  (dpkg) da imagem não são auditados por ferramenta; a confiança vem da origem oficial (AMD) e do
  digest fixado. Reavaliar no LEVEL 2 (scanner de imagem, ex.: Trivy/Grype).
- Determinismo bit a bit não é garantido na GPU; testes usam tolerância.
- O tempo do matmul (154 ms) inclui inicialização do primeiro kernel; não é benchmark.

## Critério de revisão

Reavaliar ao atualizar ROCm/kernel/driver, se `make gpu-check` falhar, ou se uma carga real
exigir `ipc: host` (ex.: DataLoader com muitos workers) — nesse caso, novo ADR com evidência.
