# Model card — Modelo B: ResNet50 com transfer learning

Valores **medidos** (`reports/results/results.json`), salvo onde indicado.

## Detalhes

| Item | Valor |
|---|---|
| Run | `t029-final-b` (`FINAL`, árvore limpa, commit `e71debb`, Gate 1) |
| Arquitetura | ResNet50 (ImageNet, `notop`, BatchNorm congelada) + global average pooling + dropout 0,2 + softmax de 38 classes |
| Parâmetros | 23.665.574 (treináveis por fase: 77.862 / 15.031.334 / 23.559.334) |
| Treino | `head` 4 épocas (Adam 1e-3) → `conv5` 3 épocas (1e-4) → `all` 3 épocas (1e-5); entropia cruzada; augmentation; batch 32; 224 px |
| Dados de treino | 100% do treino do split versionado (36.146 imagens, PlantVillage `color`) |
| Configuração | `configs/final/b.yaml` (vencedora do E7 e do E8) |
| Hardware | AMD Ryzen 7 5700X, 30 GiB de RAM, AMD Radeon RX 9060 XT (limite de 10 GiB de VRAM), ROCm 10.2.0; 1.563 s de treino |
| Pesos | `artifacts/runs/t029-final-b/model.keras` (não versionado; sha256 `5b53fe78bbb72af0…` no `run.json`) |

## Métricas

| Conjunto | Imagens | F1 macro | F1 weighted | Accuracy |
|---|---|---|---|---|
| Validação | 6.382 | 0,9836 | 0,9912 | 0,9912 |
| Teste (lido uma vez, Gate 8) | 10.709 | **0,9788** | 0,9853 | 0,9853 |

Classes com menor F1 no teste: `Strawberry___healthy` (0,865; recall 1,000, precisão 0,762), `Raspberry___healthy`
(0,902), `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` (0,906). Detalhes: `reports/experiments/t031-teste.md`.

## Uso pretendido

Trabalho acadêmico: comparar CNN do zero com transfer learning na classificação de doenças em folhas do
PlantVillage. **Não** é uma ferramenta de diagnóstico agronômico.

## Limitações

- As imagens do PlantVillage são de folhas isoladas, em fundo uniforme e condições de laboratório; o desempenho em
  fotos de campo não foi medido (hipótese não verificada: é provável que caia).
- O agrupamento por folha não garante ausência de vazamento entre treino e teste (2.080 imagens de teste sem folha
  identificada; `reports/data/split-color.md`).
- Uma seed; a melhor época foi a última (o modelo pode não ter saturado).
- Variantes `grayscale` e `segmented` (E9) não avaliadas.
