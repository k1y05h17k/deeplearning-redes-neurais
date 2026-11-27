# T-031 — Avaliação única no teste (Gate 8)

Gerado de `experiments/<run>/test_evaluation.json` e `run.json`. Valores **medidos**. Teste lido **uma vez**,
depois do Gate 8 (usuário, 2026-11-26), com os pesos congelados (sha256 conferido com o `run.json`); nenhum
modelo, limiar ou configuração foi mudado depois. Teste: split da fonte, 10.709 imagens, 38 classes.

## Validação × teste

| Modelo | Run | Treino | F1 macro val | F1 macro teste | F1 weighted teste | Accuracy val | Accuracy teste | Entropia cruzada teste |
|---|---|---|---|---|---|---|---|---|
| B (ResNet50) | `t029-final-b` | 100% (`FINAL`) | 0,9836 | **0,9788** | 0,9853 | 0,9912 | 0,9853 | 0,0406 |
| A (CNN do zero) | `t029-a-frac-0.5` | 50% (`COMPARATIVE`) | 0,8589 | **0,8628** | 0,8918 | 0,8956 | 0,8915 | 0,3827 |

Diferença B − A no teste: F1 macro 0,1160, accuracy 0,0938.

## Decodificação das imagens de teste (desvio da T-019)

| Run | Imagens decodificadas | Falhas | Decodificação (s) | Predição (s) | Dispositivo |
|---|---|---|---|---|---|
| `t029-final-b` | 10709 | 0 | 6,6 | 41,0 | `/GPU:0` |
| `t029-a-frac-0.5` | 10709 | 0 | 3,7 | 48,9 | `/GPU:0` |

Todas as imagens de teste decodificaram (a avaliação pararia, com o nome do arquivo, na primeira falha).

## Classes com menor F1 no teste

**B (ResNet50):**

| Classe | F1 | Precisão | Recall | Imagens |
|---|---|---|---|---|
| Strawberry___healthy | 0,865 | 0,762 | 1,000 | 80 |
| Raspberry___healthy | 0,902 | 1,000 | 0,821 | 162 |
| Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | 0,906 | 0,914 | 0,897 | 107 |
| Tomato___Target_Spot | 0,935 | 0,970 | 0,903 | 288 |
| Tomato___Early_blight | 0,942 | 0,985 | 0,902 | 215 |

**A (CNN do zero):**

| Classe | F1 | Precisão | Recall | Imagens |
|---|---|---|---|---|
| Tomato___Early_blight | 0,631 | 0,750 | 0,544 | 215 |
| Potato___healthy | 0,642 | 0,810 | 0,531 | 32 |
| Tomato___Target_Spot | 0,696 | 0,550 | 0,948 | 288 |
| Strawberry___healthy | 0,707 | 0,593 | 0,875 | 80 |
| Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | 0,734 | 0,793 | 0,682 | 107 |

## Leitura

- B (transfer learning) supera A no teste por 0,116 de F1 macro, coerente com a
  validação e com os cenários da T-029.
- A no teste (0,863) usa o modelo de 50% do treino; o run completo de A não foi feito (decisão do
  usuário). Os cenários a 100% (ESTIMATIVA, `t029-analise.md`) ficam entre 0,877 e 0,935 na validação.
- A matriz de confusão completa e os valores por classe estão nos `test_evaluation.json`.

## Limitações

- 1 seed por modelo no teste; A e B foram treinados com frações diferentes do treino (50% e 100%).
- O teste é o da fonte. Nenhum `leaf_id` nem sha256 aparece em mais de um split (1.068 imagens do treino da
  fonte com a folha de uma imagem de teste foram excluídas), mas isso não prova ausência de vazamento: 2.080
  imagens de teste são `fallback` (folha desconhecida) e há 2 casos de folha possivelmente repetida entre
  classes (`reports/data/split-color.md`).
