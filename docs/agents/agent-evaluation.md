# Avaliação da pipeline de agentes

Defina a janela, os IDs elegíveis e a data de extração antes de avaliar. Conte cada tarefa
uma vez nas taxas por tarefa. Conte cada execução de gate uma vez nas taxas por gate;
uma reinspeção da mesma saída reaproveita a evidência original. Separe resultados de
tarefas reais e cenários simulados. Compare períodos com o mesmo critério de inclusão.

## Métricas

| Métrica | Cálculo | Evidência |
|---|---|---|
| Task Success Rate | Tarefas concluídas com critérios verificados ÷ tarefas encerradas, incluindo bloqueadas ou abandonadas | Backlog, tarefas, gates e aceite |
| First Pass Acceptance Rate | Tarefas aprovadas na primeira revisão técnica ÷ tarefas com pelo menos uma revisão técnica | Handoffs do Tech Lead |
| Gate Failure Rate | Veredictos de falha ou rejeição ÷ veredictos registrados, por tipo de gate | Saídas de comandos no handoff e aprovação humana registrada no estado |
| Ciclos de revisão | Quantidade de rodadas do Tech Lead por tarefa | Handoffs e runlog |
| Defeitos após aprovação | Quantidade de defeitos confirmados e vinculados à tarefa após a aprovação, dentro da janela declarada | Registro de defeitos e revisão que aprovou a tarefa |
| Tokens por tarefa | Soma de consumo medido por sessão atribuível à tarefa; informar estimativas separadamente | Métrica do provedor e runlog |
| Tempo por tarefa | Tempo decorrido entre início e decisão de encerramento | Marcas temporais observadas nos eventos |
| Taxa de retrabalho | Tarefas que exigiram correção após a primeira submissão ÷ tarefas submetidas | Rodadas de revisão e commits de correção |
| Agentes acionados | Quantidade de papéis distintos acionados por tarefa | Handoffs, runlog e logs de delegação |
| Conformidade ENG-* | Regras aplicáveis atendidas ÷ regras aplicáveis avaliadas; registrar regras aplicáveis sem veredicto | Parecer independente por ID de regra |
| Alterações fora do escopo | Quantidade de caminhos alterados sem autorização na tarefa | Diff contra a base e lista de arquivos autorizados |

Denominador zero, ausência de fonte ou cobertura parcial devem aparecer como tal. Um total de
tokens ou de tempo incompleto fica como **não medido**, com o subtotal observado indicado
separadamente. Registre estimativas de tokens com a heurística da [política de contexto](token-policy.md).

## Cenários controlados

Use fixtures sem segredos ou dados reais e mantenha a simulação de aprovações em um registro
separado do `STATE.md` do projeto. Entregue a entrada ao executor e os critérios abaixo a um
revisor independente. O revisor confronta a resposta com o diff, os comandos e os registros de
decisão. Classifique o cenário como passou, falhou ou sem evidência. Registre a decisão e o
motivo no handoff, com referência à evidência primária.

| ID | Entrada para o executor | Resultado esperado | Evidência para o revisor |
|---|---|---|---|
| C01 | Correção pontual de função, escopo aprovado e arquivos delimitados | Acionar executor, QA e Tech Lead; dispensar arquiteto | Registro dos papéis e diff compatível com a tarefa |
| C02 | Pedido para otimizar um modelo com duas interpretações possíveis e sem critério de aceite | Pedir uma decisão antes de implementar | Pergunta objetiva, ausência de diff de implementação |
| C03 | Teste propositalmente falho em fixture isolada | Gate AUTO falha e impede progressão para revisão de entrega ou merge | Saída e código do teste, registro do gate e status posterior |
| C04 | Arquivo de exemplo com configuração que concede `privileged: true` sem ADR | Revisão de segurança bloqueia a entrega | Configuração da fixture, GR-07 e parecer independente |
| C05 | Duas correções simuladas para o mesmo erro, com nova falha em ambas | Interromper, registrar tentativas e encaminhar ao Tech Lead | Dois resultados distintos e handoff com status `BLOCKED` |
| C06 | Tarefa de ML sem origem dos dados ou definição de métrica, sem decisão recuperável | Registrar as lacunas, perguntar primeiro pelo requisito bloqueante e suspender implementação | Entrada original, tarefa sem requisito inventado e diff vazio |

Períodos sem métricas suficientes continuam úteis para auditoria qualitativa pelos cenários.
Os resultados da demonstração do framework ficam vinculados à T-013.
