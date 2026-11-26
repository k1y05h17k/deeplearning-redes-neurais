# T-029 — Run completo de B, análise e cenários a 100% do treino

Medido: `t029-final-b` e os runs citados (`experiments/*/run.json`). **ESTIMATIVA**: tudo o que está nas
seções de projeção e cenários. Validação inteira (6.382 imagens); o teste não foi lido (Gate 8).
Por decisão do usuário (2026-11-26: "rode no máximo 30 min de gpu"), só B teve run completo; A não
(≤ 1,56 h estimadas, limite superior). Os cenários de A abaixo substituem o run completo dele.

## Modelo B: run completo medido × projetado

| | F1 macro | F1 weighted | Accuracy | Perda val | Época mantida | Tempo |
|---|---|---|---|---|---|---|
| **Medido** `t029-final-b` (100%, épocas por fase 4+3+3) | 0,9836 | 0,9912 | 0,9912 | 0,0285 | 10/10 | 1563 s |
| Projetado (ESTIMATIVA, T-029) | 0,9844 (faixa 0,982–0,986) | — | — | — | — | ≤ 1575 s |

O valor medido cai **dentro da faixa projetada**; o erro (1 − F1) medido é 1,05 vez o projetado e
o tempo, 0,99 vez. Isso valida o método de projeção para B e dá um fator de calibração para A.
Run com árvore limpa (`dirty: false`), Gate 1 declarado, commit `e71debb`. Kernel sem erro de `amdgpu`.

## Modelo A: cenários a 100% do treino (ESTIMATIVA, sem run)

Base medida: 10% 0,6604, 25% 0,7142, 50% 0,8589 (seed 42); desvio das 3 seeds a 10%: 0,0075.
Calibração pelo B: erro projetado × 1,05. Tempo do run completo: ≤ 1,56 h (20 épocas, limite superior; ≈ 1,55 h com o fator de tempo do B, × 0,99).

| Cenário | Hipótese | F1 macro (projeção) | F1 macro (calibrado pelo B) | Diferença para B medido |
|---|---|---|---|---|
| Pessimista | ajuste dos 3 pontos (curva mais lenta), menos 1 desvio das seeds | 0,882 | 0,877 | 0,107 |
| Central | média dos dois ajustes | 0,910 | 0,906 | 0,078 |
| Otimista | ajuste 25/50% (subida recente), mais 1 desvio das seeds | 0,938 | 0,935 | 0,049 |

## Leitura dos cenários

- **B vence A em todos os cenários**, com folga de pelo menos 0,048 de F1 macro, mesmo no otimista para A. A conclusão do
  trabalho (transfer learning > CNN do zero neste dataset) não depende do run completo de A.
- **A ainda não saturou:** de 25% para 50% o erro caiu pela metade; com 100% o ganho deve continuar, mas a
  perda de validação de A oscila muito entre épocas (1 seed por fração), o que alarga a faixa.
- **Custo:** B tem 23,7 M de parâmetros contra 0,31 M de A (≈ 76×), usa só o teto de 10 épocas (4+3+3) e chega a
  0,94 com só 10% dos dados; A precisa de mais dados e mais épocas para chegar perto.
- **Para o teste (Gate 8):** espera-se (ESTIMATIVA) F1 próximo da validação para B; para A, avalia-se o melhor modelo
  medido (`t029-a-frac-0.5`, 50% do treino, `COMPARATIVE`), declarado como tal.

## E9 — variantes das imagens

**Não executado** (RF-05): a reserva de GPU não cobre os 4 runs (≈ 0,5 h) e o usuário encerrou os treinos
(2026-11-26). Hipóteses da ficha, não medidas: `segmented` reduziria o atalho pelo fundo; `grayscale`
perderia o sinal de cor das lesões e deveria piorar os dois modelos.

## Limitações

- Os cenários de A são extrapolação de 3 pontos; a calibração usa um único run completo (o de B), de outro modelo.
- O desvio das seeds foi medido a 10% e mistura inicialização e amostra.
- B pode não ter saturado: a melhor época foi a última (F1 de validação 0,9781 → 0,9790 → 0,9836 nas 3
  últimas); mais épocas poderiam melhorar B, o que só aumentaria a vantagem sobre A.
- O run completo de A não foi feito: a comparação final A × B no teste usa A treinado com 50% do treino.
