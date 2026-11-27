# PlantVillage — CNN do zero × transfer learning

Classificação de doenças em folhas de plantas (PlantVillage, 38 classes) com duas redes convolucionais em
TensorFlow/Keras: uma **CNN treinada do zero** (modelo A) e uma **ResNet50 pré-treinada no ImageNet** (modelo B).
Trabalho acadêmico; tudo roda em Docker.

**Resultado no teste (10.709 imagens, lido uma única vez):** B atinge **F1 macro 0,9788**; A, treinado com metade
dos dados, **0,8628**.

## Sumário

- [Resultados](#resultados)
- [Como ver os resultados (avaliadores)](#como-ver-os-resultados-avaliadores)
- [Dados](#dados)
- [Modelos](#modelos)
- [Plano de execução](#plano-de-execução)
- [Experimentos E1–E8](#experimentos-e1e8)
- [Recursos usados](#recursos-usados)
- [Reproduzir do zero](#reproduzir-do-zero)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Qualidade e segurança](#qualidade-e-segurança)
- [Limitações](#limitações)
- [Créditos e licença dos dados](#créditos-e-licença-dos-dados)
- [Integrantes e vídeo](#integrantes-e-vídeo)

## Resultados

Teste da fonte, avaliado **uma única vez**, com os pesos congelados (sha256 conferido):

| Modelo | Dados de treino | F1 macro | F1 weighted | Accuracy | Parâmetros | Tempo de treino |
|---|---|---|---|---|---|---|
| **B** — ResNet50, fine-tuning em 3 fases | 100% (36.146 imagens) | **0,9788** | 0,9853 | 0,9853 | 23,7 M | 1.563 s |
| **A** — CNN do zero (3 blocos, GELU, focal loss) | 50% (18.167 imagens) | **0,8628** | 0,8918 | 0,8915 | 0,31 M | 2.625 s |

Validação (6.382 imagens), F1 macro por fração do treino usada:

| Modelo | 10% | 25% | 50% | 100% | 3 seeds em 10% (média ± desvio) |
|---|---|---|---|---|---|
| A | 0,6604 | 0,7142 | 0,8589 | 0,877–0,935 (**ESTIMATIVA**) | 0,6533 ± 0,0075 |
| B | 0,9353 | 0,9638 | 0,9759 | 0,9836 | 0,9351 ± 0,0019 |

O transfer learning vence com folga em todas as frações. O run completo de A não foi feito, por limite de GPU.
Os valores de A a 100% são cenários projetados a partir da curva de aprendizado e calibrados pelo run completo de B,
que ficou dentro da projeção (0,982–0,986). Detalhes em `reports/experiments/t029-analise.md`.

Piores classes no teste:
- **B:** `Strawberry___healthy` (F1 0,865), `Raspberry___healthy` (0,902) e
  `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` (0,906).
- **A:** `Tomato___Early_blight` (0,631), `Potato___healthy` (0,642) e `Tomato___Target_Spot` (0,696). Detalhes em
  `reports/experiments/t031-teste.md`.

O notebook também mostra uma folha por classe e exemplos de acertos e erros de cada modelo na validação.

## Como ver os resultados (avaliadores)

O artefato principal é o notebook [`notebooks/relatorio.ipynb`](notebooks/relatorio.ipynb). Ele **não treina nem
prediz**: lê os resultados guardados em `reports/` e mostra a máquina em que foram obtidos. Executar o notebook não
exige GPU, internet nem o dataset; só a construção da imagem usa a rede.

**Pré-requisitos:** Docker Engine e Docker Compose v2, além de `make`.

```bash
git clone <url-do-repositório> && cd deeplearning-redes-neurais
make build-lab   # constrói a imagem com Jupyter e matplotlib (uma vez; usa a rede)
make notebook    # executa o notebook em CPU, sem rede, em poucos segundos
```

A cópia executada, com tabelas e gráficos, fica em `notebooks/executed/relatorio.ipynb`. Ela pode ser aberta no VS
Code ou em qualquer Jupyter. O container usa 1 CPU e até 2 GiB de RAM; para mudar, use `NOTEBOOK_CPUS` e
`NOTEBOOK_MEM_LIMIT`. Ele roda com o UID/GID de quem chama o `make`.

Para navegar no JupyterLab: `make lab-data` (precisa do dataset) e depois `make lab`. O endereço é
`http://172.30.88.10:8888`, numa rede Docker sem saída para a internet, e o token aparece no log.

## Dados

| Item | Valor |
|---|---|
| Fonte | [`mohanty/PlantVillage`](https://huggingface.co/datasets/mohanty/PlantVillage), revisão `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Licença | CC BY-SA 3.0 |
| Variante usada | `color`: 54.305 imagens RGB, 38 classes (14 plantas, saudáveis e doentes), 256×256 px |
| Integridade | Manifesto local com sha256 de cada arquivo (`make data-verify`); nenhuma imagem de treino decodificada falhou |

**Split agrupado por folha.** Uma mesma folha física aparece em várias fotos. Para que fotos da mesma folha não
caiam em splits diferentes (vazamento), o split agrupa as imagens pelo `leaf_id`. A seed é 42 e o arquivo
versionado, com sha256, é `reports/data/split-color.csv`.

| Split | Imagens | Folhas (grupos) | Como foi formado |
|---|---|---|---|
| Treino | 36.146 | 12.293 | Treino da fonte, menos validação e exclusões |
| Validação | 6.382 | 2.173 | 15% das 42.528 imagens que restam do treino da fonte após as exclusões, `StratifiedGroupKFold` (3 de 20 partes) |
| Teste | 10.709 | 4.003 | Teste da fonte, sem alteração |
| Excluídas | 1.068 | 545 | Imagens do treino da fonte com a mesma folha de uma imagem de teste |

Medições completas em `reports/data/plantvillage.md` e `reports/data/split-color.md`.

**Pré-processamento:**
- Imagens redimensionadas para 224×224 (bilinear), em RGB float [0, 255]; a normalização fica dentro de cada modelo.
- Augmentation só no treino: flips horizontal e vertical, rotação de ±15°, brilho e contraste de ±10%. Não altera
  o matiz, que é informativo para doenças.

## Modelos

| | A — CNN do zero | B — Transfer learning |
|---|---|---|
| Base | 3 blocos com duas convoluções 3×3 cada (BatchNorm + GELU) e max pooling, 32–128 filtros | ResNet50 ImageNet (`notop`), BatchNorm congelada |
| Cabeça | Global average pooling → Dense 128 (GELU) → dropout 0,5 → softmax 38 | Global average pooling → dropout 0,2 → softmax 38 |
| Regularização | L2 1e-4 nas convoluções e na densa | Dropout; LR baixa nas camadas pré-treinadas |
| Perda | Focal loss (γ = 2) | Entropia cruzada |
| Otimizador | Adam 1e-3, até 20 épocas, early stopping (paciência 5) | Adam em 3 fases: cabeça 4 épocas (1e-3) → `conv5` 3 épocas (1e-4) → tudo 3 épocas (1e-5) |
| Parâmetros | 309.766 | 23.665.574 |

As duas configurações saíram dos experimentos E1–E8. Os model cards estão em `reports/model-cards/`.

## Plano de execução

O orçamento total era de **10 h de GPU** (uma AMD de uso doméstico). Treinar todas as variações com o treino inteiro
não caberia nele, então o plano foi comparar barato, confirmar o vencedor e só então gastar com o treino completo:

1. **Caracterizar os dados e fixar o split** (por folha, versionado com sha256) antes de qualquer treino.
2. **Smoke test e baselines** de A e B, para medir o throughput real e, com ele, fixar os tetos de GPU de cada etapa.
3. **Comparativos E1–E8 numa amostra de 10% do treino** (3.699 imagens, folhas inteiras, seed 42), avaliados na
   validação. Um fator muda por vez, e o vencedor de um grupo vira a base do próximo.
4. **Curva de aprendizado** (10, 25 e 50%) e **3 seeds** em 10%, para medir o ganho com mais dados e o ruído entre
   runs.
5. **Projeção a 100% (ESTIMATIVA)** e **um run completo de B**, para confirmar a projeção. O de A foi substituído
   por cenários, por limite de GPU.
6. **Avaliação única no teste**, liberada só depois de os modelos estarem congelados: B a 100% e A a 50%.
7. **Notebook-relatório**, executável em CPU com os resultados guardados.

**Regra de seleção** (definida antes dos experimentos; ver `reports/experiments/t026-fichas.md`):
- vence o maior F1 macro na validação;
- diferenças menores que 0,005 são empate, desempatado pela menor entropia cruzada na validação, depois pelo menor
  tempo e depois pelo menor número de parâmetros;
- o teste nunca é usado para escolher.

**Orçamento de GPU:**

| Categoria | Teto | Usado (medido) |
|---|---|---|
| Preliminar (smoke e baselines) | 0,5 h | 0,21 h |
| Comparativos (E1–E8, curva, seeds) | 5,5 h | 4,93 h |
| Finais (run completo) | 3,5 h | 0,43 h |
| Reserva | 0,5 h | 0 h |
| **Total** | **10 h** | **5,58 h** |

## Experimentos E1–E8

F1 macro na validação, com treino na amostra de 10%. O vencedor está em **negrito**.

| Grupo | Fator | Opções (F1 macro) | Vencedor |
|---|---|---|---|
| E1 (A) | Blocos convolucionais | 3: **0,5240** · 4 (baseline): 0,4716 · 5: 0,4708 | 3 blocos |
| E2 (A) | Neurônios da densa | 128: **0,5949** · 256: 0,5240 · 512: 0,4942 | 128 |
| E3 (A) | Ativação | ReLU: 0,5949 · ELU: 0,5272 · GELU: **0,6153** | GELU |
| E4 (A) | Regularização | dropout 0,5: 0,6153 · dropout 0,3: 0,5418 · L2 1e-4: **0,6408** | L2 1e-4 |
| E5 (A) | Perda | entropia cruzada: 0,6408 · pesos por classe: 0,5173 · focal: **0,6604** · label smoothing: 0,5732 | Focal |
| E6 (A) | Otimizador | Adam: **0,6604** · AdamW: 0,6539 · SGD: 0,6234 · RMSprop: 0,4604 | Adam |
| E7 (B) | Fine-tuning | cabeça + `conv5`: 0,8866 · só cabeça: 0,9102 · cabeça → `conv5` → tudo: **0,9353** | 3 fases |
| E8 (A) | Augmentation | com: **0,6604** · sem: 0,5773 | Com |
| E8 (B) | Augmentation | com: **0,9353** · sem: 0,9374 (empate; decidido pela entropia cruzada) | Com |

A discussão de cada grupo está no notebook e em `reports/experiments/` (t027, t028). O E9, que compararia as
variantes color, grayscale e segmented, não foi executado.

## Recursos usados

| Recurso | Valor |
|---|---|
| CPU | AMD Ryzen 7 5700X (8 núcleos, 16 threads), 30 GiB de RAM; container limitado a 12 CPUs e 24 GiB |
| GPU | AMD Radeon RX 9060 XT, 16 GiB, ROCm 10.2.0; limitada a 10 GiB, porque a mesma GPU atende o desktop |
| Sistema | Ubuntu 26.04 (host, kernel 7.0), Ubuntu 24.04 (container) |
| Software | Python 3.12, TensorFlow 2.21 (compilado para ROCm), Keras 3.16, scikit-learn, Docker Compose |
| Tempo de GPU | 5,58 h de 10 h, somando todos os runs (33 completos) |
| Teste | 41 s de predição (B) e 49 s (A), na GPU |

Os valores de hardware e de versão estão gravados em cada `run.json` e aparecem no notebook.

## Reproduzir do zero

Opcional. Exige GPU AMD com ROCm (perfil `rocm`, `make build-rocm`, imagem de cerca de 40 GB); qualquer alvo de
treino também roda em CPU com `SERVICE=dev`, bem mais devagar.

```bash
make build && make build-rocm            # imagens CPU e ROCm
make data-ingest                         # baixa o PlantVillage na revisão fixada (~2,2 GB, rede)
make data-manifest && make data-verify   # manifesto sha256 dos arquivos e conferência
make data-profile && make data-split     # caracterização e split por folha (reports/data)
make weights-ingest                      # pesos ImageNet da ResNet50 (~95 MB, rede)

make train CONFIG=configs/comparative/e5-focal.yaml RUN_ID=<id>   # um run (repetir por YAML)
make train CONFIG=configs/final/b.yaml RUN_ID=<id> GATE_1=1       # run completo (árvore limpa)
make test-eval RUNS="<id-B> <id-A>" GATE_8=1                      # avaliação única no teste
make samples                             # miniaturas de reports/samples (CPU; nunca usa o teste)
make results                             # atualiza reports/results/results.json
make notebook                            # executa o notebook
```

Cada run grava `experiments/<id>/run.json`, com configuração, métricas, histórico, tempo, hardware e commit, e
`artifacts/runs/<id>/model.keras`. Nenhum dos dois é versionado. Perfis e serviços Docker estão descritos em
[`docker/README.md`](docker/README.md); `make help` lista todos os alvos.

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| `notebooks/relatorio.ipynb` | Notebook-relatório (artefato principal) |
| `reports/results/results.json` | Resultados de todos os runs completos (métricas, histórico, tempo, hardware, teste) |
| `reports/experiments/` | Relatórios por etapa: baselines (t025), fichas (t026), E1–E6 (t027), E7–E8 (t028), curva e projeção (t029), teste (t031) |
| `reports/model-cards/` | Model cards dos modelos A e B |
| `reports/samples/` | Miniaturas das folhas: uma por classe (treino) e acertos/erros na validação (CC BY-SA 3.0) |
| `reports/data/` | Caracterização do dataset e split por folha (`split-color.csv`, com sha256) |
| `configs/` | Um YAML por run: `preliminary/` (smoke e baselines), `comparative/` (E1–E8), `curve/` (curva e seeds), `final/` (runs completos) |
| `src/deeplearning_redes_neurais/` | Dados, pipeline `tf.data`, modelos, treino, avaliação, amostras e exportação dos resultados |
| `tests/` | Testes unitários e de ML (`make check`) |
| `docker/`, `compose.yaml`, `Makefile` | Imagens, serviços e comandos |

`data/`, `experiments/` e `artifacts/` ficam fora do Git: dataset, registros de runs e pesos.

## Qualidade e segurança

```bash
make check   # lint (ruff), tipos (mypy strict), testes (pytest), segredos (gitleaks) e auditoria de dependências
```

- **Containers:** sem privilégios (`cap_drop: ALL`, `no-new-privileges`) e com o repositório montado só para leitura.
  Só os alvos que baixam algo usam rede.
- **Proteção do teste:** os testes automáticos garantem que não há folha nem imagem repetida entre splits. O
  pipeline recusa ler o teste fora da avaliação final, e essa avaliação se recusa a rodar duas vezes no mesmo
  modelo.
- **Rastreabilidade:** cada resultado aponta para o split (sha256), a configuração, o commit e os pesos (sha256).

## Limitações

- **A no teste:** foi avaliado com 50% do treino, e o seu valor a 100% é **ESTIMATIVA**.
- **Seeds:** cada configuração teve um seed, exceto as 3 seeds medidas nos vencedores. Diferenças pequenas entre
  runs podem ser ruído.
- **Vazamento:** o agrupamento por folha não garante que ele não exista. 2.080 imagens de teste não têm folha
  identificada.
- **Fotos de laboratório:** o PlantVillage tem folhas isoladas, em fundo uniforme. O desempenho em fotos de campo
  não foi medido.
- **Comparativos na amostra:** o ranking dos comparativos, feito com 10% do treino, pode mudar com o treino
  completo.

## Créditos e licença dos dados

Dataset: Hughes e Salathé (2015), *An open access repository of images on plant health to enable the development of
mobile disease diagnostics*; Mohanty, Hughes e Salathé (2016), *Using Deep Learning for Image-Based Plant Disease
Detection*. Distribuído sob [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). As miniaturas em
`reports/samples/` são derivadas e seguem a mesma licença.

## Integrantes e vídeo

Em ordem alfabética:

- Denia 
- Estevam
- Flavio Leao
- Gabriel Almeida
- Kiyoshi Takahama

Vídeo (até 5 min): link a preencher pelo grupo.
