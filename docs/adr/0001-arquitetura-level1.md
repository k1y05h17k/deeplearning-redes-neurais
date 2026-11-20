# ADR-0001 — Arquitetura inicial LEVEL 1 (Prototype)

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-20 |
| Decisores | Usuário (Gate A); Software Architect, ML Architect, MLOps (proposta) |
| Tarefa | T-004 (registro); decisão tomada na Fase 2 |

## Contexto

- Não há problema de negócio, dataset nem modelo definidos. O objetivo é um engineering
  framework reutilizável, operado por agentes (Claude Code, Codex CLI).
- Host (auditoria da Fase 1, 2026-11-20): Ubuntu 26.04.1 LTS, kernel 7.0.0-44, Ryzen 7 5700X,
  32 GB RAM, Radeon RX 9060 XT 16 GB (gfx1200, KFD ativo), Docker 29.10 + Compose v5.8,
  Python 3.14.4 no host, sem ROCm no host, usuário fora dos grupos `render`/`video`
  (acesso aos dispositivos via ACL de sessão).
- O venv pré-existente em `~/workspace/python/.venv` está quebrado (criado para Python 3.13,
  removido do sistema) — evidência a favor de um ambiente containerizado.
- ROCm 10.2.0 (release notes de 2026-11-18) suporta oficialmente Ubuntu 26.04.1 (kernel 7.0 GA)
  e gfx1200. A página "system requirements" consultada na Fase 1 estava desatualizada (7.14).

## Decisão

| Tema | Decisão |
|---|---|
| Nível | LEVEL 1 — Prototype; controles de LEVEL 2/3 catalogados, não ativados |
| Ambiente | Docker como fonte de verdade; Python do host não é usado |
| Perfis | `cpu` (padrão, CI, fallback) e `rocm` (opcional, validado por spike T-007) |
| Imagem ROCm candidata | `rocm/pytorch:rocm10.2.0_ubuntu26.04_py3.14_pytorch_release_2.15.0` (fixar digest) |
| Python | 3.14 nos dois perfis (paridade) |
| Dependências | `uv` + `pyproject.toml` + `uv.lock` |
| Configuração | YAML validado por Pydantic |
| Experimentos | Tracking local em arquivos: `experiments/<run_id>/`, imutável |
| Dados | `data/raw` imutável; versionamento por manifesto de hashes sha256 |
| Qualidade | ruff, mypy, pytest, pip-audit, gitleaks (via container) → `make check` |
| Git / CI | Git local; uma branch por tarefa; `make ci` local; sem remoto por enquanto |
| Agentes | Engenharia apenas (categoria A); fonte canônica em `.agents/`; adaptadores finos |
| Subagentes | Só revisores no Claude Code (Tech Lead, QA, Security); revisão cruzada Codex ↔ Claude opcional |
| Catálogo ENG-* | Domínios ativos com arquivo; condicionais registrados como N/A com gatilho |

## Alternativas consideradas

| Alternativa | Motivo da rejeição |
|---|---|
| venv no host + ROCm instalado no host | Altera o host; acopla o projeto à instalação local; venv atual já quebrou uma vez |
| MLflow + DVC + serviços no Compose desde o início | Prematuro (YAGNI) sem dados nem modelo; reavaliar no LEVEL 2 |
| Orquestrador programático (OpenAI Agents SDK / Claude Agent SDK) | Sem necessidade de execução automatizada ou handoffs dinâmicos; adiado |
| Reutilizar `data-science/jupyter/deeplearningProject` | Usuário optou por diretório novo |

## Consequências

- Positivas: host intocado; ambiente reproduzível; custo operacional baixo; um só lugar para regras.
- Negativas: imagens grandes (ROCm ~15–25 GB); no perfil `rocm` o torch vem da imagem, não do lock.
- Riscos: tag ROCm 10.2 recém-publicada (fallback: `rocm10.1.0_ubuntu26.04_py3.14`); processo
  baseado em Markdown depende da disciplina do agente (mitigado por gates automáticos e revisão).

## Decisões adiadas

Problema de negócio, dados, modelo, métricas, banco de dados, API, remoto Git / GitHub Actions,
MLflow, DVC, Agents SDK, agentes de aplicação, LEVEL 2/3.

## Fontes (consultadas em 2026-11-20)

- ROCm Core SDK 10.2.0 release notes — https://rocm.docs.amd.com/en/latest/release.html
- Tags `rocm/pytorch` — API do Docker Hub (`hub.docker.com/v2/repositories/rocm/pytorch/tags`)
- Claude Code: sub-agents, slash-commands/skills, memory, permissions — https://code.claude.com/docs/en/
- Codex skills — https://learn.chatgpt.com/docs/build-skills

## Critério de revisão

Reavaliar quando: (a) houver requisito de negócio aprovado; (b) houver mais de um colaborador ou
remoto Git; (c) houver dados sensíveis; (d) o spike ROCm (T-007) falhar.
