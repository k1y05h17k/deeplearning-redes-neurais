# Registro de débito técnico

Regras: [ENG-DEBT](../engineering-standards/debt.md). Riscos de segurança aceitos ficam no ADR
correspondente; aqui só a referência.

| ID | Problema | Impacto | Risco | Custo | Prioridade | Recomendação | Critério de resolução | Origem |
|---|---|---|---|---|---|---|---|---|
| TD-001 | `scripts/` fora do mypy (`files = ["src"]`) | `gpu_check.py` sem checagem de tipos | BAIXO | Baixo | P2 | Incluir `scripts` em `[tool.mypy].files` | `make typecheck` cobre `scripts/` | Revisão T-007 |
| TD-002 | `uv_build` (build backend) fora do `uv.lock`, só com faixa `>=0.13,<0.14` | Build do pacote pode variar dentro da faixa | BAIXO | Baixo | P2 | Fixar versão exata | `build-system.requires` com `==` | Security T-005 (aceito no LEVEL 1) |
| TD-003 | Checagem de integridade dos revisores lista `.git/hooks`, mas não faz hash do conteúdo | Alteração do conteúdo de um hook existente não seria detectada | BAIXO | Baixo | P2 | `sha256sum .git/hooks/*` na checagem | `pipeline.md` §6 atualizado | Revisão T-003b |
| TD-004 | Pacotes AMD e pacotes do sistema da imagem ROCm sem auditoria | Vulnerabilidade nesses pacotes não é detectada | MÉDIO | Médio | P2 | Avaliar scanner de imagem (ex.: SBOM + scanner) no LEVEL 2 | Ferramenta escolhida em ADR | ADR-0003 |
| TD-005 | No perfil ROCm, torch vem da imagem (fora do lock) e o Python difere do CPU (3.14.4 × 3.14.10) | Diferença de comportamento entre perfis | BAIXO | Baixo | P3 | Reavaliar a cada atualização da imagem ROCm | Versões registradas por run (ENG-EXP-002) | ADR-0003 |
| TD-006 | `.env` legível no serviço `dev` (sem rede) | Código no container pode ler variáveis locais | BAIXO | Baixo | P3 | Montar `.env` só onde for necessário, quando houver segredo real | Primeiro segredo real definido | Security T-006 (aceito) |
