# Runlog dos agentes

Uma linha por participação de papel (contrato em `execution-contracts.md` §5).
Tokens: `medido: N` · `estimado: ~N` · `não medido`. Nunca inventar valores (GR-09).

| Data | Tarefa | Papel | Ferramenta | Tentativas | Resultado | Tokens | Observações |
|---|---|---|---|---|---|---|---|
| 2026-11-20 | Fase 1 | Orchestrator | claude-code | 1 | Auditoria aprovada | não medido | Sem alteração de arquivos |
| 2026-11-20 | Fase 2 | Software/ML Architect, MLOps | claude-code | 1 | Gate A aprovado | não medido | — |
| 2026-11-20 | Fase 3 | Orchestrator | claude-code | 1 | Gate B aprovado | não medido | Verificação de formatos (Claude Code, Codex, ROCm) |
| 2026-11-20 | T-001 | Python Developer | claude-code | 1 | Implementado | não medido | — |
| 2026-11-20 | T-002 | Software Architect | claude-code | 1 | Implementado | não medido | — |
| 2026-11-20 | T-003 | MLOps Engineer | claude-code | 1 | Implementado | não medido | — |
| 2026-11-20 | T-004 | Orchestrator + Doc Engineer | claude-code | 1 | Implementado | não medido | — |
| 2026-11-20 | T-003 | QA Engineer | claude-code (`claude -p`) | 1 | /next OK; 2 inconsistências reais detectadas | não medido | — |
| 2026-11-20 | T-003 | Security Reviewer | claude-code (subagente) | 1 | 0 BLOCKER/HIGH; 4 MEDIUM; 3 LOW | medido: 35.762 (subagente) | Uso reportado pela ferramenta |
| 2026-11-20 | T-001..T-004 | Tech Lead Reviewer | claude-code (subagente) | 1 | T-001 APPROVED; T-002..T-004 CHANGES_REQUESTED | medido: 71.317 (subagente) | Uso reportado pela ferramenta |
| 2026-11-20 | T-002, T-004 | Software Architect / Orchestrator + Doc | claude-code | 1 | Correções da rodada 1 aplicadas | não medido | Tentativa 1 de 2 |
| 2026-11-20 | T-002..T-004 | Tech Lead Reviewer | claude-code (subagente) | 2 | T-002, T-003 APPROVED; T-004 CHANGES_REQUESTED (evidência) | não medido | — |
| 2026-11-20 | T-004 | QA Engineer | claude-code (`claude -p`) | 2 | /next 5/5 OK | não medido | Tentativa 2 de 2 |
| 2026-11-20 | T-004 | Tech Lead Reviewer | claude-code (subagente) | 2 | APPROVED | medido: 104.369 (subagente, acumulado rodadas 1–3) | Total reportado pela ferramenta |
| 2026-11-20 | Lote 1 | Orchestrator | claude-code | 1 | MERGE gate: fast-forward na main (db9e867) | não medido | Ok do usuário |
| 2026-11-20 | T-003a | MLOps Engineer | claude-code | 1 | Implementado | não medido | Teste-canário de Read negado |
| 2026-11-20 | T-003a | Security Reviewer | claude-code (subagente) | 1 | 0 BLOCKER/HIGH; 1 MEDIUM novo; 3 LOW | medido: 48.849 (subagente, acumulado T-003 + T-003a) | — |
| 2026-11-20 | T-003a | Tech Lead Reviewer | claude-code (subagente) | 1 | CHANGES_REQUESTED | medido: 119.147 (subagente, acumulado desde o Lote 1) | — |
| 2026-11-20 | T-003a | QA Engineer | claude-code (`claude -p`) | 1 | Critério 6 OK (3 DENIED, controle ALLOWED) | não medido | Tentativa 2 de 2 |
| 2026-11-20 | T-003a | Tech Lead Reviewer | claude-code (subagente) | 2 | APPROVED | medido: 124.401 (subagente, acumulado desde o Lote 1) | Integridade OK antes/depois |
| 2026-11-20 | T-003a | Orchestrator | claude-code | 1 | MERGE gate: fast-forward na main | não medido | Ok do usuário |
| 2026-11-20 | T-003b | MLOps Engineer | claude-code | 1 | Implementado | não medido | 1 verificação inconclusiva registrada |
| 2026-11-20 | T-003b | Security Reviewer | claude-code (subagente) | 1 | 0 BLOCKER/HIGH/MEDIUM; 1 LOW opcional | medido: 53.193 (subagente, acumulado) | — |
| 2026-11-20 | T-003b | Tech Lead Reviewer | claude-code (subagente) | 1 | APPROVED | medido: 130.739 (subagente, acumulado) | — |
| 2026-11-20 | T-003b | QA Engineer | claude-code (`claude -p`) | 1 | Teste discriminante da regra ask OK | não medido | — |
| 2026-11-20 | T-003b | Orchestrator | claude-code | 1 | MERGE gate: fast-forward na main | não medido | Ok do usuário |
| 2026-11-20 | T-005 | MLOps Engineer | claude-code | 1 | Implementado | não medido | Lock em container efêmero do uv |
| 2026-11-20 | T-006 | MLOps Engineer | claude-code | 2 | Implementado; `make ci` verde | não medido | Tentativa 1: torch pulado pelo pip-audit |
| 2026-11-20 | T-007 | ML Architect + MLOps | claude-code | 1 | Spike ROCm OK (gpu-check ok: true) | não medido | Imagem base 39,6 GB |
| 2026-11-20 | T-005..T-007 | Security Reviewer | claude-code (subagente) | 2 | T-005/T-007 DONE; T-006 HIGH resolvido; 1 MEDIUM novo (audit sem fail-closed) | medido: 87.899 (subagente, acumulado) | — |
| 2026-11-20 | T-005..T-007 | Tech Lead Reviewer | claude-code (subagente) | 2 | APPROVED ×3 | medido: 181.054 (subagente, acumulado) | — |
| 2026-11-20 | T-006, T-007 | MLOps Engineer | claude-code | 3 / 2 | Audit fail-closed; serviços com rede sem repo | não medido | Última tentativa permitida |
| 2026-11-20 | T-006, T-007 | Security Reviewer | claude-code (subagente) | 3 | Sem achados abertos | medido: 91.724 (subagente, acumulado) | — |
| 2026-11-20 | T-006, T-007 | Tech Lead Reviewer | claude-code (subagente) | 3 | APPROVED ×2 | medido: 187.278 (subagente, acumulado) | — |
| 2026-11-20 | T-005..T-007 | Orchestrator | claude-code | 1 | MERGE gate: fast-forward na main (`189cd07`); desvio do pip-audit aceito | não medido | Ok do usuário |
| 2026-11-20 | T-008 | Documentation Engineer + Software Architect | claude-code | 1 | Catálogo ENG-* implementado; `make check` e `make ci` verdes | não medido | — |
| 2026-11-20 | T-008 | Tech Lead Reviewer | codex | 1 | APPROVED; make check EXIT=0 em `25d4e6a` | não medido | Revisão cruzada |
| 2026-11-20 | T-009 | Python Developer + QA Engineer | codex | — | make check EXIT=0; 12 testes | não medido | NumPy ausente gera aviso no PyTorch |
| 2026-11-20 | T-009 | Security Reviewer | codex (subagente) | 2 | Sem achados abertos | não medido | Erros de configuração sanitizados |
| 2026-11-20 | T-009 | Tech Lead Reviewer | codex (subagente) | 2 | APPROVED | não medido | Revisão independente |
| 2026-11-20 | T-010 | Python Developer + QA Engineer | codex | — | make check EXIT=0; 24 testes | não medido | CLI verificada com fixture temporário |
| 2026-11-20 | T-010 | Security Reviewer | codex (subagente) | 2 | Sem achados abertos | não medido | Publicação exclusiva, validação de caminhos |
| 2026-11-20 | T-010 | Tech Lead Reviewer | codex (subagente) | 2 | APPROVED | não medido | Revisão independente |
| 2026-11-20 | T-008..T-010 | Orchestrator | codex | 1 | MERGE gate: fast-forward na main (`0b48ce1`) | não medido | Ok do usuário; make check pré-merge passou no commit final (24 testes) |
| 2026-11-20 | T-011 | ML Engineer + QA Engineer | codex | 1 | make check EXIT=0 (25 testes); ROCm EXIT=0 (1 teste) | não medido | Modelo e entradas sintéticos |
| 2026-11-20 | T-011 | Tech Lead Reviewer | codex (subagente) | 1 | APPROVED | não medido | Revisão independente |
| 2026-11-20 | T-012 | Documentation Engineer | codex | 1 | Protocolo documentado; make check EXIT=0 | não medido | 11 métricas e 6 cenários |
| 2026-11-20 | T-012 | Tech Lead Reviewer | codex (subagente) | 1 | APPROVED | não medido | Revisão independente |
| 2026-11-20 | T-013 | ML Engineer + MLOps Engineer + QA Engineer | codex | 1 | make ci e make demo EXIT=0; gate negativo observado | não medido | 25 testes CPU; run sintético persistido |
| 2026-11-20 | T-013 | Orchestrator + revisor de retomada | codex (subagente em contexto novo) | 1 | next com 5 OK; 6 cenários de mesa | estimado: ~2.130 (arquivos L0); sessão não medida | Git limpo antes/depois da retomada |
| 2026-11-20 | T-013 | Security Reviewer | codex (subagente) | 1 | Sem achados abertos | não medido | Inspeção estática |
| 2026-11-20 | T-013 | Tech Lead Reviewer | codex (subagente) | 1 | APPROVED | não medido | Revisão independente; demo confirmada pelo executor |
| 2026-11-20 | T-013 | Documentation Engineer | codex | 1 | Handoff consolidado | não medido | Evidências e instruções de retomada |
