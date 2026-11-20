# CLAUDE.md — adaptador do Claude Code

As instruções canônicas do projeto estão em `AGENTS.md`, importado abaixo.
Este arquivo contém **apenas** o que é específico do Claude Code. Não duplique regras aqui.

@AGENTS.md

## Específico do Claude Code

- **Subagentes** (`.claude/agents/`): somente revisores — `tech-lead-reviewer`, `qa-engineer`,
  `security-reviewer`. Cada um apenas aponta para o papel canônico em `.agents/roles/`.
  Papéis executores rodam na sessão principal (evita contexto duplicado).
- **Delegação**: ao chamar um subagente, envie só o ID da tarefa, o handoff anterior e a base do
  diff. Nunca o histórico da sessão nem conteúdo de `.env`.
- **`/next`**: skill canônica em `.agents/skills/next/`, exposta via symlink `.claude/skills/next`.
- **Permissões** (`.claude/settings.json`): regras `deny`/`ask` são parte do controle de segurança
  (ENG-SEC/ENG-AGENT). Não as contorne nem as enfraqueça; alterações exigem tarefa e revisão do
  Security Reviewer. Preferências pessoais vão em `.claude/settings.local.json` (não versionado).
- **Custo**: quando a sessão exibir consumo (ex.: `/cost`), registre em `docs/agents/runlog.md`
  como `medido`; caso contrário, `não medido`.
