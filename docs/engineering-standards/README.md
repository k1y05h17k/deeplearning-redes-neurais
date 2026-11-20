# Catálogo de Engineering Standards (ENG-*)

Fonte única das regras de engenharia verificáveis do projeto. Regras de comportamento dos agentes
ficam em `.agents/global-rules.md` (GR-*); quando uma regra ENG-* corresponde a uma GR, ela
referencia a GR e só acrescenta como verificar.

**Uso (token-policy §2):** carregue apenas o arquivo do domínio citado na tarefa (L2). Nunca o
catálogo inteiro.

## 1. Formato de uma regra

```
### ENG-<DOM>-NNN — Título
Nível · Severidade · Verificação (auto | revisão | pendente T-NNN)
- Regra · Motivação · Critérios · Exemplo (conforme / violação) · Verificação
- Gatilho (só se a regra depende de algo que ainda não existe) · Exceções · Evidência
```

- **IDs estáveis:** nunca reutilizar nem renumerar. Regra removida fica com `REVOGADA (data, motivo)`.
- **Exceções** e **Evidência**, quando omitidas, seguem o padrão das tabelas abaixo.
- **Verificação `auto`** cita um comando que existe no repositório e foi executado na tarefa que
  criou ou alterou a regra. **`pendente T-NNN`** indica a tarefa que cria a verificação; até lá,
  a regra é verificada por revisão.

## 2. Níveis e severidades

| Nível | Significado (master prompt §3) |
|---|---|
| P0 | Obrigatório em qualquer projeto |
| P1 | Obrigatório quando o componente ou risco existe |
| P2 | Recomendado conforme o crescimento |
| P3 | Opcional ou avançado |

| Severidade | Efeito no merge gate | Exceção padrão |
|---|---|---|
| BLOCKER | Impede o merge | Só por ADR aceito pelo usuário |
| HIGH | Impede o merge | Justificativa na tarefa + aceite explícito do usuário |
| MEDIUM | Corrigir na tarefa ou registrar em `docs/architecture/tech-debt.md` | Aceite do Tech Lead |
| LOW | Recomendação | Não exige registro |

Evidência padrão: comando e resultado no campo `TESTS` do handoff (GR-08) ou veredicto do revisor.

## 3. Domínios (LEVEL 1, ADR-0001)

| Domínio | Status | Arquivo ou gatilho de ativação |
|---|---|---|
| ENG-CODE — Clareza e legibilidade | ATIVO | [code.md](code.md) |
| ENG-MOD — Modularidade e DRY | ATIVO | [mod.md](mod.md) |
| ENG-TEST — Testes automatizados | ATIVO | [test.md](test.md) |
| ENG-ERR — Tratamento de erros | ATIVO | [err.md](err.md) |
| ENG-DOC — Documentação | ATIVO | [doc.md](doc.md) |
| ENG-SEC — Segurança | ATIVO | [sec.md](sec.md) |
| ENG-REQ — Requisitos | ATIVO | [req.md](req.md) |
| ENG-STATIC — Análise estática | ATIVO | [static.md](static.md) |
| ENG-REVIEW — Code review | ATIVO | [review.md](review.md) |
| ENG-ARCH — Arquitetura e ADRs | ATIVO | [arch.md](arch.md) |
| ENG-DEBT — Débito técnico | ATIVO | [debt.md](debt.md) |
| ENG-DATA — Dados | ATIVO | [data.md](data.md) |
| ENG-ML — Engenharia de ML | ATIVO | [ml.md](ml.md) |
| ENG-EXP — Experimentos e reprodutibilidade | ATIVO | [exp.md](exp.md) |
| ENG-CONTAINER — Docker e ambientes | ATIVO | [container.md](container.md) |
| ENG-CI — Integração contínua (local) | ATIVO | [ci.md](ci.md) |
| ENG-AGENT — Engenharia de agentes | ATIVO | [agent.md](agent.md) |
| ENG-TOKEN — Contexto e tokens | ATIVO | [token.md](token.md) |
| ENG-OBS — Observabilidade (leve) | ATIVO | [obs.md](obs.md) |
| ENG-RESOURCE — Recursos computacionais | ATIVO | [resource.md](resource.md) |
| ENG-GOV — Governança e rastreabilidade | ATIVO-mínimo | [gov.md](gov.md) (controles de LEVEL 3 inativos) |
| ENG-SOLID — Princípios SOLID | ATIVO-mínimo | [solid.md](solid.md) |
| ENG-OO — Polimorfismo e abstrações | ATIVO-mínimo | [oo.md](oo.md) |
| ENG-LSP — Substituição de Liskov | ATIVO-mínimo | [lsp.md](lsp.md) (regras valem quando houver polimorfismo) |
| ENG-DESIGN — Padrões de projeto | ATIVO-mínimo | [design.md](design.md) |
| ENG-DB — Database engineering | N/A | Gatilho: requisito aprovado de banco de dados |
| ENG-ORM — Impedance mismatch | N/A | Gatilho: banco relacional com mapeamento objeto-relacional |
| ENG-ORM-INHERITANCE — TPH / TPT / TPC | N/A | Mesmo gatilho do ENG-ORM; ao ativar, aplicar o checklist do master prompt §5 e registrar ADR |
| ENG-API — Contratos de API | N/A | Gatilho: serviço exposto (HTTP, gRPC, CLI pública) com requisito aprovado |
| ENG-PERF — Performance | N/A | Gatilho: requisito de tempo, throughput, latência ou memória |
| ENG-SCALE — Escalabilidade | N/A | Gatilho: requisito de volume ou de execução distribuída |
| ENG-MLOPS — Ciclo de vida de modelos | N/A | Gatilho: modelo usado fora de experimento (registry, drift, release) |

**Persistência no LEVEL 1:** só arquivos locais (`data/`, `experiments/`, `artifacts/`). Não há
banco relacional, logo as estratégias Table-per-Hierarchy, Table-per-Type e
Table-per-Concrete-Class não se aplicam (master prompt §5).

## 4. Mudanças no catálogo

Criar, alterar ou revogar regra exige tarefa própria, revisão do Tech Lead e, se mudar
severidade BLOCKER/HIGH, ok do usuário. Ativar um domínio N/A exige o gatilho registrado num
requisito ou ADR.
