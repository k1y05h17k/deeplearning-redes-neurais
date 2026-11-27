# Model card — Modelo A: CNN treinada do zero

Valores **medidos** (`reports/results/results.json`), salvo os marcados como **ESTIMATIVA**.

## Detalhes

| Item | Valor |
|---|---|
| Run avaliado | `t029-a-frac-0.5` (`COMPARATIVE`, 50% do treino, commit `96a69c3`, árvore suja: `dirty: true` no `run.json`). Sem run completo: limite de 30 min de GPU (decisão do usuário) |
| Arquitetura | 3 blocos de duas convoluções 3×3 (BatchNorm + GELU) e max pooling, filtros 32–128; global average pooling; Dense 128 (GELU); dropout 0,5; L2 1e-4 nas convoluções e na densa; softmax de 38 classes |
| Parâmetros | 309.766 |
| Treino | Focal loss (γ = 2), Adam 1e-3, até 20 épocas, paciência 5 (parou na época 18; mantida a 13); augmentation; batch 32; 224 px |
| Dados de treino | 50% do treino do split versionado (18.167 imagens, folhas inteiras, seed 42) |
| Configuração | `configs/curve/a-frac-0.5.yaml` (vencedora de E1–E6 e do E8, `configs/comparative/e5-focal.yaml`) |
| Hardware | AMD Ryzen 7 5700X, 30 GiB de RAM, AMD Radeon RX 9060 XT (limite de 10 GiB de VRAM), ROCm 10.2.0; 2.625 s de treino |
| Pesos | `artifacts/runs/t029-a-frac-0.5/model.keras` (não versionado; sha256 `e7e3acf48f2d78fc…` no `run.json`) |

## Métricas

| Conjunto | Imagens | F1 macro | F1 weighted | Accuracy |
|---|---|---|---|---|
| Validação | 6.382 | 0,8589 | 0,8976 | 0,8956 |
| Teste (lido uma vez, Gate 8) | 10.709 | **0,8628** | 0,8918 | 0,8915 |
| Validação com 100% do treino | — | 0,877–0,935 (**ESTIMATIVA**, cenários de `t029-analise.md`) | — | — |

Classes com menor F1 no teste: `Tomato___Early_blight` (0,631), `Potato___healthy` (0,642), `Tomato___Target_Spot`
(0,696). Detalhes: `reports/experiments/t031-teste.md`.

## Uso pretendido

Trabalho acadêmico: linha de base sem pré-treino para comparar com o transfer learning (modelo B). **Não** é uma
ferramenta de diagnóstico agronômico.

## Limitações

- Treinado com metade dos dados; o valor a 100% é estimado, não medido.
- A perda de validação oscila muito entre épocas; os comparativos usaram uma seed (desvio de 0,0075 de F1 macro
  entre 3 seeds na amostra de 10%).
- As mesmas limitações de dados do modelo B (imagens de laboratório, vazamento por folha não excluído).
