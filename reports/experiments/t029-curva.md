# T-029 — Curva de aprendizado, 3 seeds e projeção a 100%

Gerado de `experiments/*/run.json`. Valores **medidos**, salvo a seção de projeção (**ESTIMATIVA**).
Validação inteira (6.382 imagens); o teste não foi lido. Vencedores das T-027/T-028; frações aninhadas do
treino com seed 42 (a de 10% está contida na de 25%, que está na de 50%); seeds 43 e 44 sorteiam outra
amostra de 10% e outra inicialização. GPU AMD RX 9060 XT com cap de 10 GiB, sem XLA.

## Modelo A (CNN do zero, `e5-focal`)

### Curva de aprendizado (seed 42)

| Fração | Run | F1 macro | F1 weighted | Accuracy | Época mantida | Épocas | Tempo (s) | s/época |
|---|---|---|---|---|---|---|---|---|
| 10% | `t027-e5-focal` | 0,6604 | 0,7356 | 0,7545 | 16 | 20 | 758,2 | 37,9 |
| 25% | `t029-a-frac-0.25` | 0,7142 | 0,7968 | 0,8013 | 11 | 16 | 1259,9 | 78,7 |
| 50% | `t029-a-frac-0.5` | 0,8589 | 0,8976 | 0,8956 | 13 | 18 | 2625,3 | 145,8 |

### 3 seeds na amostra de 10%

| Seed | Run | F1 macro | Accuracy | Tempo (s) |
|---|---|---|---|---|
| 42 | `t027-e5-focal` | 0,6604 | 0,7545 | 758,2 |
| 43 | `t029-a-seed-43` | 0,6454 | 0,7247 | 621,7 |
| 44 | `t029-a-seed-44` | 0,6543 | 0,7242 | 767,9 |

F1 macro: média 0,6533 ± 0,0075 (desvio padrão amostral, n = 3).

## Modelo B (ResNet50, `e7-full-finetune`)

### Curva de aprendizado (seed 42)

| Fração | Run | F1 macro | F1 weighted | Accuracy | Época mantida | Épocas | Tempo (s) | s/época |
|---|---|---|---|---|---|---|---|---|
| 10% | `t028-e7-full-finetune` | 0,9353 | 0,9558 | 0,9563 | 9 | 10 | 344,7 | 34,5 |
| 25% | `t029-b-frac-0.25` | 0,9638 | 0,9751 | 0,9754 | 8 | 10 | 543,3 | 54,3 |
| 50% | `t029-b-frac-0.5` | 0,9759 | 0,9822 | 0,9823 | 8 | 10 | 891,6 | 89,2 |

### 3 seeds na amostra de 10%

| Seed | Run | F1 macro | Accuracy | Tempo (s) |
|---|---|---|---|---|
| 42 | `t028-e7-full-finetune` | 0,9353 | 0,9563 | 344,7 |
| 43 | `t029-b-seed-43` | 0,9332 | 0,9547 | 347,2 |
| 44 | `t029-b-seed-44` | 0,9369 | 0,9583 | 343,1 |

F1 macro: média 0,9351 ± 0,0019 (desvio padrão amostral, n = 3).

## Projeção a 100% do treino (ESTIMATIVA)

Lei de potência do erro, `1 − F1 macro = a · fração^b`, ajustada por mínimos quadrados em log-log (ADR-0006).
Dois ajustes: com os 3 pontos (10/25/50%) e só com 25/50%. A faixa vai do menor ao maior dos dois,
alargada pelo desvio padrão das 3 seeds a 10%. Tempo: s/época linear na fração (validação fixa + treino
proporcional), vezes o teto de épocas (limite superior; o early stopping pode parar antes).

| Modelo | Ajuste 10/25/50% | F1 a 100% | Ajuste 25/50% | F1 a 100% | Faixa (± desvio das seeds) | s/época a 100% | Tempo a 100% |
|---|---|---|---|---|---|---|---|
| A | 0,1108 · f^-0,527 | 0,8892 | 0,0696 · f^-1,019 | 0,9304 | 0,882–0,938 | 280,8 | ≤ 5.616 s (1,56 h, 20 épocas) |
| B | 0,0156 · f^-0,615 | 0,9844 | 0,0161 · f^-0,587 | 0,9839 | 0,982–0,986 | 157,5 | ≤ 1.575 s (0,44 h, 10 épocas) |

GPU da T-029 (parte COMPARATIVE): 2,06 h em 8 runs. Kernel sem erro de `amdgpu`.

## Limitações

- A projeção é extrapolação de 3 pontos com 1 seed por fração; o ponto de 25% de A está abaixo da tendência
  (a perda de validação de A oscila muito entre épocas), por isso a faixa de A é larga.
- O desvio das 3 seeds mistura a variação da inicialização e a da amostra (a seed sorteia as duas).
- O tempo a 100% é limite superior pelo teto de épocas e não mede o I/O de um treino com o conjunto
  inteiro; o desvio das seeds foi medido a 10% e aplicado a 100% (escolha de método).
- Imagens de treino por amostra (recontadas no QA): 10% 3.699, 25% 9.132, 50% 18.167; seeds 43 e 44 a 10%:
  3.734 e 3.721. Frações reais (folhas inteiras): 0,102 / 0,253 / 0,503; os ajustes usam as nominais
  (efeito pequeno na projeção).
- O run completo (`FINAL`, Gate 1) mede o valor real ao lado da projeção.
- Todos os runs têm `dirty: true` (arquivos aprovados das T-027/T-028 não commitados); código de treino do
  commit `96a69c3`.
