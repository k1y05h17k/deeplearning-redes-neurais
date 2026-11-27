# PlantVillage — CNN do zero × transfer learning

Trabalho acadêmico de classificação de doenças em folhas (PlantVillage, variante `color`, 38 classes) que compara
uma **CNN treinada do zero** (modelo A) com uma **ResNet50 pré-treinada no ImageNet** (modelo B), em
TensorFlow/Keras, tudo em Docker.

## Resultado

Teste da fonte (10.709 imagens), lido **uma única vez** com os modelos congelados:

| Modelo | Treino | F1 macro (teste) | Accuracy (teste) | Parâmetros |
|---|---|---|---|---|
| B — ResNet50, fine-tuning em 3 fases | 100% | **0,9788** | 0,9853 | 23,7 M |
| A — CNN do zero (3 blocos, GELU, focal loss) | 50% | **0,8628** | 0,8915 | 0,31 M |

O transfer learning vence com folga. A diferença aparece também na validação, em todas as frações de treino e
em todos os cenários estimados para A com 100% dos dados (0,877–0,935, **ESTIMATIVA**: o run completo de A não
foi feito por limite de GPU). Detalhes e limitações: notebook e `reports/`.

## Como ver os resultados (avaliadores)

Pré-requisitos: Docker Engine + Docker Compose. Não precisa de GPU nem de internet para executar o notebook
(só para construir a imagem).

```bash
make build-lab   # imagem com Jupyter e matplotlib (uma vez; precisa de rede)
make notebook    # executa notebooks/relatorio.ipynb em CPU, sem rede, em poucos segundos
```

O container usa 1 CPU e até 2 GiB de RAM (`NOTEBOOK_CPUS` e `NOTEBOOK_MEM_LIMIT` mudam isso) e roda com o
UID/GID de quem chama o `make`, então funciona em qualquer usuário do host. A cópia executada fica em
`notebooks/executed/relatorio.ipynb`. O notebook **não treina nem prediz**: lê os
resultados guardados em `reports/results/results.json` e mostra a máquina em que foram obtidos (AMD Ryzen 7
5700X, 30 GiB de RAM, AMD Radeon RX 9060 XT com ROCm).

## Onde está cada coisa

| Caminho | Conteúdo |
|---|---|
| `notebooks/relatorio.ipynb` | Notebook-relatório (artefato principal) |
| `reports/results/results.json` | Resultados de todos os runs completos (métricas, histórico, tempo, hardware, teste) |
| `reports/experiments/` | Relatórios por etapa: baselines (t025), fichas (t026), E1–E6 (t027), E7–E8 (t028), curva e projeção (t029), teste (t031) |
| `reports/model-cards/` | Model cards dos modelos A e B |
| `reports/data/` | Perfil do dataset e split por folha (`split-color.csv`, com sha256) |
| `configs/` | Um YAML por run: `comparative/` (E1–E8), `curve/` (curva e seeds), `final/` (runs completos) |
| `src/deeplearning_redes_neurais/` | Pipeline de dados, modelos, treino, avaliação e exportação dos resultados |
| `tests/` | Testes (`make check`) |

## Reproduzir o treino (opcional, precisa de GPU)

```bash
make data-verify                                         # confere data/raw contra o manifesto
make train CONFIG=configs/final/b.yaml RUN_ID=<id> GATE_1=1   # GPU AMD com ROCm (SERVICE=dev para CPU)
make test-eval RUNS="<id>" GATE_8=1                      # avaliação única no teste
make results                                             # atualiza reports/results/results.json
```

O dataset (`mohanty/PlantVillage`, revisão `9e97599…`, CC BY-SA 3.0) e os pesos ImageNet não são versionados
(`data/`, `experiments/` e `artifacts/` ficam fora do Git). Perfis e alvos do Docker: [`docker/README.md`](docker/README.md).

## Qualidade

```bash
make check   # lint, typecheck, testes e segredos em container CPU sem rede; a auditoria de dependências usa rede
```
