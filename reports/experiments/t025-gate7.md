# T-025 — Smoke real, baselines na amostra e throughput (Gate 7)

Data: 2026-11-25. Máquina do treino: AMD Ryzen 7 5700X (16 threads, 30,2 GiB), container com 12 CPUs e
24 GiB; GPU AMD Radeon RX 9060 XT (15,9 GiB de VRAM, TensorFlow limitado a 10.240 MiB); ROCm 10.2.0;
TensorFlow 2.21.0-dev, Keras 3.16 (imagem ROCm); Ubuntu 26.04.1 LTS. O split de teste não foi lido.

Valores **medidos** salvo onde está escrito ESTIMATIVA.

## Gate 6 — smoke real na GPU

| Run | Treino | Épocas | Perda de treino | F1 macro (val) | Duração |
|---|---|---|---|---|---|
| `t025-smoke-a` | 1% | — | — | — | 46 s (FAILED: autotuner do XLA no último batch) |
| `t025-smoke-a2` | 1% | 1 | 3,25 | 0,005 | 39 s |
| `t025-smoke-b` | 1% | 1 + 1 + 1 (head, conv5, all) | 3,23 → 1,36 → 0,37 | 0,581 | 102 s |

Correção: o treino passou a compilar sem XLA (`jit_compile=False`), como o benchmark da T-015. Log do kernel
sem mensagens do `amdgpu` durante todos os runs; sessão gráfica intacta.

## Amostra do treino (seed 42; 36.146 imagens de treino, 38 classes; validação inteira: 6.382)

| Fração pedida | Imagens | Fração obtida | Por classe (mín–máx) | Menor classe |
|---|---|---|---|---|
| 10% | 3.699 | 10,23% | 10,0–13,7% | 12 imagens |
| 25% | 9.132 | 25,26% | 25,0–26,9% | 28 imagens |
| 50% | 18.167 | 50,26% | 50,0–51,9% | 52 imagens |

A amostra de 10% da curva de aprendizado é a mesma dos comparativos (mesma seed).

## Baselines PRELIMINARY na amostra de 10% (até 10 épocas; early stopping pela perda de validação)

| Run | Modelo | Épocas | Época mantida | F1 macro | F1 weighted | Accuracy | Perda val | Duração |
|---|---|---|---|---|---|---|---|---|
| `t025-baseline-a` | A (4 blocos, Adam 1e-3) | 10 | 8ª | 0,343 | 0,500 | 0,510 | 1,940 | 286 s |
| `t025-baseline-b` | B (head 4 ép. 1e-3, conv5 6 ép. 1e-4) | 4 + 6 | 9ª | 0,922 | 0,947 | 0,949 | 0,163 | 298 s |

F1 macro por época — A: 0,004 0,008 0,032 0,243 0,236 0,218 0,306 0,343 0,175 0,407 (perda de validação
oscilando de 1,94 a 7,92). B: 0,786 0,834 0,869 0,889 | 0,885 0,867 0,885 0,905 0,922 0,901.
**O modelo A não convergiu em 10 épocas** (F1 ainda subindo; perda de validação instável).

## Throughput com dados reais (amostra de 10%, batch 32, 224 px, cache e augmentation; 2ª época)

| Configuração | Imagens/s de treino | Predição da validação | Época de 10% com validação |
|---|---|---|---|
| Pipeline `tf.data` sozinha (sem modelo) | 2.036–2.198 | — | — |
| A | 177,9 | 5,5 s (1.171 img/s) | 26,2 s |
| B `head` | 420,7 | 17,2 s (371 img/s) | 26,0 s |
| B `conv5` (BN congelada) | 326,6 | 16,3 s (391 img/s) | 27,6 s |
| B `all` (BN congelada) | 153,9 | 16,1 s (396 img/s) | 40,2 s |

A pipeline não é o gargalo: o treino é limitado pela GPU. Os números de A e B `head` batem com o
benchmark sintético do ADR-0004 (177,3 e 436,2 img/s); B `all` com BN congelada: 153,9 (o ADR-0004 mediu
135,8 com BN treinando). A primeira época de cada run custa cerca de 12 a 26 s a mais (compilação e cache).

## Inferência em CPU (RNF-08; 4 CPUs e 8 GB, imagem CPU, Keras 3.15.1, modelos salvos pela imagem ROCm)

| Modelo | Validação inteira (6.382) | Imagens/s |
|---|---|---|
| A | 290 s | 22,0 |
| B | 468 s | 13,6 |

Os modelos salvos na GPU (Keras 3.16) carregam na imagem CPU (Keras 3.15.1) com `safe_mode`. Consequência
para a T-032: o notebook não deve refazer a predição da validação ou do teste (5 a 8 min por modelo nessa
máquina); usa os resultados guardados e, no máximo, prediz poucas imagens de exemplo.

## Horas de GPU do novo plano — ESTIMATIVA (revisada após o QA, com a decisão do Gate 7)

Base: tempo por época medido acima (validação inteira fixa; parte de treino escalada pelo número de imagens):
A 26,2 s em 10%, 56,8 s em 25%, 107,6 s em 50%, 208,6 s em 100%; B `head` 103,1 s, `conv5` 126,9 s e
`all` 251,0 s em 100%. Cada run soma ~26 s pela 1ª época (compilação e cache). Até 20 épocas em A e 10 em B
em todos os runs de amostra (ADR-0006, Gate 7), inclusive curva e seeds; limite superior (o early stopping
reduz). Contas feitas com valores não arredondados; só o resultado é arredondado.

| Bloco | Runs | Conta (s) | Horas (ESTIMATIVA) | Teto (RNF-05) |
|---|---|---|---|---|
| PRELIMINARY (feito) | 5 runs + medição | 770,9 dos runs + 273 do script | 0,29 (medido) | 0,5 |
| Comparativos E1–E8 em 10% | 16 de A, 4 de B | 16 × 549 + 4 × 300 | 2,77 | |
| Curva 25% e 50% | 2 de A, 2 de B | A 1.162 + 2.178; B 447 + 699 | 1,25 | |
| 3 seeds na amostra de 10% | 2 extras de A, 2 de B | 2 × 549 + 2 × 300 | 0,47 | |
| **COMPARATIVE** | | 16.168 | **4,49** | 5 |
| Run completo de A | 1 | 20 × 208,6 + 26 | 1,17 | |
| Run completo de B | 1 | 4 × 103,1 + 16 × 126,9 + 26 (até 20 × 251,0 + 26 com `all`) | 0,69–1,40 | |
| **FINAL** | | 6.667–9.244 | **1,85–2,57** | 4 |
| **Total** | | | **6,6–7,4** | 10 |

Notas:
- Os 273 s do script de medição são o tempo de parede anotado na execução; o JSONL só guarda as seções
  cronometradas (258,5 s) e não permite reconstituí-los.
- O throughput veio de `scripts/measure_pipeline.py`, que usa a mesma pipeline e o mesmo modelo dos runs (o
  critério pedia "a partir dos runs"); os tempos por época dos logs dos runs são coerentes (A ~25 s, B 23–26 s).
- VRAM: o cap de 10.240 MiB foi aplicado e está no `run.json`; o pico de uso não foi registrado. "Sessão
  gráfica intacta" é observação do executor durante os runs.

## Gate 7 — decisão do usuário (2026-11-25): opção 2, A com até 20 épocas; tetos 0,5/5/4/0,5 h

Com até 10 épocas, os comparativos de A (E1–E6) comparariam quem aprende mais rápido nas primeiras
épocas, não a qualidade final: o baseline A não convergiu. Opções apresentadas:
1. Manter 10 épocas (plano aprovado), registrando essa limitação.
2. A com até 20 épocas na amostra de 10%, remanejando o teto (PRELIMINARY 0,5, COMPARATIVE 5, FINAL 4,
   RESERVE 0,5).

Na apresentação, a opção 2 foi estimada em COMPARATIVE ≈ 3,9 h e total ≈ 6,1–6,8 h: a conta só estendia os
16 comparativos de A. O QA (2026-11-25) apontou que as 20 épocas valem também para a curva e os seeds de A;
com isso e a 1ª época contada em todos os runs, a estimativa acima é COMPARATIVE ≈ 4,5 h (≤ 5 h) e total
≈ 6,6–7,4 h (≤ 10 h). A decisão e os tetos continuam válidos.
