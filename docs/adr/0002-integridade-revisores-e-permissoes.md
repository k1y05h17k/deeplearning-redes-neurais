# ADR-0002 — Integridade dos revisores e limites das regras de permissão

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-20 |
| Decisores | Usuário (opção "a"); Security Reviewer, MLOps Engineer |
| Tarefa | T-003a |

## Contexto

O Security Reviewer (T-003) encontrou 4 achados MEDIUM:
1. `Read(./.env)` não cobre leitura via Bash (`cat .env`) nem subdiretórios.
2. `Bash(rm -rf *)` é contornável (`rm -fr`, `rm -r -f`).
3. `docker run --privileged *` só casa com a flag na primeira posição.
4. Subagentes revisores têm Bash irrestrito; "não editar" é só instrução.

A documentação do Claude Code confirma que padrões de Bash que restringem argumentos são frágeis
(`/bin/rm`, `sh -c '...'` não casam) e que regras de permissão são aplicadas pela ferramenta, não
pelo modelo.

## Decisão

- Regras de leitura/edição ancoradas na raiz do projeto (`/**/...`), preservando as antigas (`./...`).
- `rm` e `docker run`/`docker compose` passam a exigir confirmação (`ask`); `--privileged` em
  qualquer posição de `docker` é negado; variantes de instalação de pacotes também exigem confirmação.
- Revisores mantêm Bash (necessário para `git diff` e verificações), com **verificação de
  integridade** pelo orquestrador antes e depois (pipeline §6). Mudança detectada → veredicto descartado.
- Credenciais típicas de data science adicionadas ao `.gitignore`.

## Alternativas consideradas

| Alternativa | Motivo da rejeição |
|---|---|
| Remover Bash dos revisores | Impede `git diff` e a execução de verificações; o revisor perde a evidência própria |
| Sandbox do Claude Code com `denyRead` | Mais forte, mas afeta toda a sessão e exige validação própria; adiado para LEVEL 2 |
| Hook PreToolUse bloqueando `.env` em comandos Bash | Exige script e testes próprios; adiado para LEVEL 2 |
| Aceitar o risco sem mudanças | Lote 2 introduz Docker e pip, onde os achados 2 e 3 passam a importar |

## Consequências

- Positivas: superfície de erro acidental menor; revisores auditáveis; nenhum controle afrouxado.
- Negativas: mais confirmações em `rm`, `docker run` e `docker compose` diretos (via `make` não há prompt).
- **Risco residual (aceito no LEVEL 1):** um comando Bash ainda pode ler `.env` ou contornar padrões
  (`/bin/rm`, `sh -c`). Mitigação: GR-05, gates humanos, `.env` sem segredos reais no LEVEL 1.
- **Lacunas LOW da revisão de segurança da T-003a:** fechadas na T-003b por decisão do usuário
  ("2a"): deny de Read/Edit para `.env.production`/`.env.development`, Read para `*.p12` e
  `credentials*.json`; deny para `git -c … push` e `git --no-pager push`; ask para
  `python -m pip install`, `uv add`, `uv sync`, `conda install`, `git checkout .`,
  `git checkout HEAD -- …`, `git stash drop`, `git stash clear`. `docker run --privileged=true`
  segue coberto pelo ask de `docker run`. Outras variantes continuam possíveis (ver risco residual).
- **LOW residual da T-003b — aceito pelo usuário (2026-11-20, "aceitar"):** sem regra para
  `git checkout <ref> -- f`, `git checkout -f`, `git switch --discard-changes`, `.env.test`,
  `.env.staging`. Reavaliar junto com o critério de revisão deste ADR.
- A verificação de integridade cobre arquivos ignorados (`--ignored`), refs, stash e os dois
  arquivos de settings que dão permissões persistentes (`.claude/settings.local.json`,
  `~/.claude/settings.json`), além de `.git/config` e `.git/hooks/` (execução persistente via Git).
  Ela não cobre escrita arbitrária em outros locais fora do repositório.

## Critério de revisão

Reavaliar ao entrar no LEVEL 2, ao surgir segredo real em `.env`, ou se um revisor alterar o
repositório (detecção pela verificação de integridade).
