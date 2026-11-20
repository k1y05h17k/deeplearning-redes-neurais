# ENG-RESOURCE — Recursos computacionais

Formato e padrões de exceção/evidência: [README](README.md) §1–2.

### ENG-RESOURCE-001 — Limites em todo container
P1 · MEDIUM · auto
- **Regra:** todo serviço do `compose.yaml` herda limites de CPU, memória e `shm` configuráveis
  (`DEV_CPUS`, `DEV_MEM_LIMIT`, `DEV_SHM_SIZE` em `.env.example`).
- **Verificação:** `docker compose --profile cpu --profile rocm config` mostra `cpus`, `mem_limit` e
  `shm_size` em cada serviço.

### ENG-RESOURCE-002 — Treino longo exige aprovação e limites
P1 · HIGH · revisão
- **Regra:** execução fora de `make check` que treina modelo, usa GPU por tempo prolongado ou baixa
  dados grandes exige ok do usuário e limites declarados na tarefa (épocas, tempo máximo, memória).
- **Verificação:** registro do ok e dos limites no arquivo da tarefa.

### ENG-RESOURCE-003 — Recursos liberados
P2 · LOW · auto + revisão
- **Regra:** arquivos e recursos abertos com gerenciador de contexto (`with`).
- **Verificação:** `make lint` (ruff `SIM115`); Tech Lead Reviewer.

### ENG-RESOURCE-004 — Disco considerado antes de baixar imagens ou dados
P2 · LOW · revisão
- **Regra:** antes de baixar imagem ou dataset grande, verificar espaço livre (`df -h`); a imagem
  ROCm tem 39,6 GB (ADR-0003). Limpeza (`docker system prune`) exige autorização (GR-03).
- **Verificação:** saída de `df -h` registrada na tarefa.
