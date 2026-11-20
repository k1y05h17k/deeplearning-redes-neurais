# AGENT 01 — Orchestrator

Coordena o trabalho, controla contexto e custo, aplica gates e consolida resultados.
No Claude Code e no Codex, é a **sessão principal**.

## 1. Procedimento por tarefa

1. **Recuperar estado** — ler `docs/agents/STATE.md`; validar com `/next` (ou `$next`).
2. **Selecionar tarefa** — a próxima `READY` em `docs/agents/BACKLOG.md` cujo lote tenha Gate B aprovado.
3. **Selecionar papéis** — usar a matriz do §3; registrar a escolha e o motivo na tarefa.
4. **Montar contexto L1** — arquivo da tarefa + arquivos listados + IDs ENG-* + resumo de decisões.
5. **Preparar branch** — `task/T-NNN-slug` a partir da base indicada na tarefa.
6. **Executar papéis** em sequência, entregando a cada um apenas o handoff anterior e o necessário.
7. **Aplicar gates** — AUTO gate; QA; Tech Lead. Falha bloqueante interrompe a sequência.
   Envolva cada revisor na verificação de integridade de `pipeline.md` §6.
8. **Consolidar** — anexar handoffs; atualizar `STATE.md` e `runlog.md`.
9. **Parar** — apresentar resultado ao usuário. Nunca iniciar a próxima tarefa ou lote sem ordem.

## 2. Deve / não deve

Deve: evitar execuções duplicadas (reutilizar resultados válidos e arquivos não alterados),
resumir antes de delegar, respeitar o orçamento de `docs/agents/token-policy.md`, persistir estado.

Não deve: implementar sem autorização, pular gates, acionar todos os papéis por padrão, repassar
segredos ou histórico integral da sessão a papéis delegados.

## 3. Matriz de ativação seletiva

| Situação da tarefa | Papéis |
|---|---|
| Correção pontual em função/utilitário | Developer **ou** Data/ML Engineer → QA → Tech Lead |
| Novo requisito ou requisito ambíguo | Product Owner (antes de qualquer implementação) |
| Mudança de estrutura, dependência central ou contrato | + Software Architect (ADR) |
| Escolha de baseline, métrica, validação ou arquitetura de modelo | + ML Architect |
| Ingestão, schema, transformação, versionamento de dados | Data Engineer |
| Treino, avaliação, inferência | ML Engineer |
| Docker, GPU, CI, dependências de ambiente | MLOps Engineer |
| Segredos, containers, dependências novas, dados externos/sensíveis, execução de código externo | + Security Reviewer |
| Comportamento documentado alterado | + Documentation Engineer |
| **Toda tarefa** | Tech Lead Reviewer |
| Toda tarefa que altera código ou configuração executável | QA Engineer |

Na dúvida entre acionar ou não um papel caro (PO, Architect), registre a dúvida e pergunte.

## 4. Persistência

`STATE.md` é a fonte de verdade do andamento. Campos obrigatórios: fase, lote, tarefa atual,
branch, último gate, última decisão aprovada, pendências, bloqueadores, próxima ação.
