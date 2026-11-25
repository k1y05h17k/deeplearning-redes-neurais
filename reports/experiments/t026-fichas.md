# T-026 — Fichas dos experimentos E1 a E9

Data: 2026-11-25. Protocolo: ADR-0006 (um fator por vez a partir do baseline; o vencedor de um grupo segue
para o próximo). Fichas escritas **antes** dos runs comparativos; nenhum resultado abaixo é medido, salvo os
baselines PRELIMINARY da T-025, citados só como contexto (não entram em comparação).

## Comum a todas as fichas

| Item | Valor |
|---|---|
| Dataset | PlantVillage, variante `color`, revisão `9e97599868962bd0079b8db4b7f1efa9185fa1e7` (`data/raw/plantvillage/`) |
| Split | `reports/data/split-color.csv`, sha256 `856626bf09a4617baa9af14f1d596faa4db8edc4beabfeb31891688c0e016574` |
| Treino | Amostra de 10% (`train_fraction: 0.1`, seed 42): 3.699 imagens, folhas inteiras, 10,0–13,7% por classe |
| Validação | Inteira (6.382 imagens). O teste não é lido antes do Gate 8 |
| Seed | 42 (1 seed por run comparativo) |
| Categoria | `COMPARATIVE`; nunca comparado com `PRELIMINARY` ou `FINAL` |
| Resolução e batch | 224 px, batch 32; compilado sem XLA |
| Épocas | Modelo A: até 20, paciência 5. Modelo B: até 10 no total das fases, paciência 3 (Gate 7) |
| Early stopping | Pela perda de validação; o modelo guardado é o da melhor época |
| Seleção | F1 macro da validação. Se `|ΔF1| < 0,005`: menor perda de validação; depois menor tempo de treino; depois menos parâmetros |
| Métricas registradas | F1 macro, F1 weighted e accuracy da validação, perda de validação, histórico por época, tempo, parâmetros |
| Artefatos | `experiments/<run>/` (`run.json`, `progress.json`, histórico, `evaluation.json`) e `artifacts/runs/<run>/model.keras` |
| Configuração | Um YAML por run em `configs/comparative/`; a 1ª linha de cada variante diz a base (`# base: <arquivo>`) e `tests/unit/test_comparative_configs.py` garante que só a variável do grupo muda |
| Run ID | `t027-<nome do YAML>` (modelo A) e `t028-<nome do YAML>` (modelo B e E8) |

Paciência 5 em A (a do PRELIMINARY era 3): a perda de validação do baseline A oscilou entre 1,94 e 7,92 com o
F1 ainda subindo (T-025); com paciência 3, uma oscilação pararia o run cedo demais. B convergiu estável.

Custo (ESTIMATIVA, limite superior, a partir do throughput medido na T-025): run de A ≈ 549 s (20 × 26,2 s +
1ª época); run de B ≈ 286–333 s conforme as fases. As variantes de A são projetadas com o throughput do
baseline de 4 blocos; variantes mais pesadas custam mais (acompanhar o consumo do teto COMPARATIVE).

Os YAMLs dos grupos E2 a E6 e E8 dependem do vencedor do grupo anterior e são escritos quando o grupo começa
(T-027/T-028), com a mesma convenção e o mesmo teste. Nesta tarefa existem os baselines, o E1 e o E7.

## Baselines comparativos

| Run | Modelo | Configuração |
|---|---|---|
| `t027-baseline-a` | A | 4 blocos (32–256 filtros), Dense 256, ReLU, dropout 0,5, L2 0, Adam 1e-3, entropia cruzada, augmentation |
| `t028-baseline-b` | B | ResNet50 ImageNet, dropout 0,2; `head` 4 ép. (1e-3) + `conv5` 6 ép. (1e-4), BN congelada, Adam, augmentation |

Os baselines PRELIMINARY da T-025 tinham outras épocas e paciência; por isso os comparativos têm baseline próprio.

## E1 — Número de blocos convolucionais (modelo A)

- **Hipótese:** mais blocos aumentam o campo receptivo e o F1 macro até um ponto; com 10% do treino, 5 blocos
  podem sobreajustar.
- **Variável:** `model.blocks` ∈ {3, **4** (baseline), 5}. Filtros dobram por bloco a partir de 32.
- **Controladas:** todo o resto do baseline A.
- **Runs:** `e1-blocks-3`, `e1-blocks-5` (+ baseline) — 2 runs novos, ≈ 0,31 h.
- **Aceite:** os três runs `COMPLETE`; vencedor pelo critério de seleção; tabela com F1, perda, tempo e parâmetros.

## E2 — Neurônios da camada densa (modelo A)

- **Hipótese:** depois do GAP, o tamanho da densa muda pouco o F1; 512 pode sobreajustar com poucos dados.
- **Variável:** `model.dense_units` ∈ {128, **256**, 512}.
- **Controladas:** vencedor do E1.
- **Runs:** 2 novos, ≈ 0,31 h. **Aceite:** como no E1.

## E3 — Funções de ativação (modelo A)

- **Hipótese:** ELU e GELU, mais suaves que ReLU, podem estabilizar a perda de validação que oscilou no baseline;
  efeito esperado pequeno no F1.
- **Variável:** `model.activation` ∈ {**relu**, elu, gelu}.
- **Controladas:** vencedor do E2. **Runs:** 2 novos, ≈ 0,31 h. **Aceite:** como no E1.

## E4 — Regularização (modelo A)

- **Hipótese:** com 10% do treino, regularização melhora a generalização; dropout menor pode ajudar se o modelo
  estiver subajustado em 20 épocas.
- **Variável:** (`model.dropout`, `model.l2`) ∈ {(**0,5**, 0), (0,3, 0), (0,5, 1e-4)}.
- **Controladas:** vencedor do E3. **Runs:** 2 novos, ≈ 0,31 h. **Aceite:** como no E1.

## E5 — Função de perda e estratégias relacionadas (modelo A)

- **Hipótese:** as classes são desbalanceadas (a menor tem 12 imagens na amostra); pesos por classe ou focal loss
  aumentam o F1 macro (classes raras), talvez à custa da accuracy; label smoothing reduz a sobreconfiança.
- **Variável:** `loss` ∈ {**entropia cruzada**, entropia cruzada com pesos balanceados, entropia cruzada com label
  smoothing 0,1, focal γ = 2}.
- **Controladas:** vencedor do E4. **Runs:** 3 novos, ≈ 0,46 h. **Aceite:** como no E1.

## E6 — Otimizadores (modelo A)

- **Hipótese:** Adam e AdamW convergem mais rápido em 20 épocas que SGD; SGD com momentum pode generalizar
  melhor se convergir.
- **Variável:** (`optimizer`, LR) ∈ {(**Adam**, 1e-3), (AdamW, 1e-3, weight decay 1e-4), (RMSprop, 1e-3), (SGD,
  1e-2, momentum 0,9)}. O LR acompanha o otimizador (SGD usa o LR usual dele).
- **Controladas:** vencedor do E5. **Runs:** 3 novos, ≈ 0,46 h. **Aceite:** como no E1.

## E7 — Estratégias de transfer learning (modelo B)

- **Hipótese:** com poucos dados, o fine-tuning parcial (`conv5`) supera só a cabeça; o fine-tuning completo
  pode sobreajustar. A fase 3 (`all`) só segue para o run completo se vencer aqui (ADR-0006).
- **Variável:** fases, sempre com 10 épocas no total e BN congelada:
  - `e7-head-only`: `head` 10 ép. (1e-3);
  - **baseline**: `head` 4 (1e-3) + `conv5` 6 (1e-4);
  - `e7-full-finetune`: `head` 4 (1e-3) + `conv5` 3 (1e-4) + `all` 3 (1e-5).
- **Controladas:** todo o resto do baseline B. **Runs:** 2 novos, ≈ 0,17 h. **Aceite:** como no E1.

## E8 — Data augmentation (modelos A e B)

- **Hipótese:** augmentation (flips, rotação ±15°, brilho e contraste ±10%) ajuda mais o modelo do zero que o
  pré-treinado; sem augmentation, A sobreajusta mais cedo.
- **Variável:** `training.augmentation` ∈ {**true**, false}.
- **Controladas:** A: toda a configuração do vencedor do E6; B: toda a do vencedor do E7.
- **Runs:** 2 novos (1 de A, 1 de B), ≈ 0,24 h. **Aceite:** como no E1, por modelo.

## E9 — Variantes das imagens (condicional, RF-05)

- **Hipótese:** a variante `segmented` (fundo removido) reduz o atalho pelo fundo; `grayscale` perde o sinal de
  cor da lesão e deve piorar.
- **Variável:** variante ∈ {**color**, grayscale, segmented}, nos vencedores de A e de B.
- **Controladas:** toda a configuração do vencedor do E8 de cada modelo (épocas, seed 42, fração de 10%); muda
  só a variante e, com ela, o split.
- **Dataset e split:** mesma revisão do dataset (`9e97599…`), variantes `grayscale` e `segmented`; um split por
  variante com as mesmas folhas em treino, validação e teste que o split `color` (sha256 próprio, gravado no
  `split_sha256` do YAML). Esses splits ainda não existem: exigem tarefa própria antes dos runs.
- **Condição:** só com sobra da reserva (0,5 h). Custo ≈ 4 runs (2 variantes × A e B) ≈ 0,5 h (ESTIMATIVA): não
  cabe com folga.
- **Aceite:** se executado, como no E1, por modelo (cada variante contra o `color` do mesmo modelo). Se não
  couber na reserva, o E9 fica registrado como **não executado**, com o motivo (RF-05).

## Ordem e custo do bloco COMPARATIVE (ESTIMATIVA)

| Ordem | Runs | Horas |
|---|---|---|
| T-027: baseline A, E1 → E6 | 1 + 2 + 2 + 2 + 2 + 3 + 3 = 15 | 2,29 |
| T-028: baseline B, E7, E8 (A e B) | 1 + 2 + 2 = 5 | 0,49 |
| **Comparativos E1–E8** | **20 (16 de A, 4 de B)** | **2,78** |

Curva de aprendizado, 3 seeds e projeção ficam na T-029. O `t025-gate7.md` estimou os comparativos em 2,77 h
com 300 s por run de B; aqui B é estimado por fase (286–333 s), o que dá 2,78 h e o COMPARATIVE total ≈ 4,50 h
de 5 h (ESTIMATIVA). Limitação a registrar: o `seed` do run também sorteia a amostra, então o desvio padrão das 3
seeds mistura a variação da inicialização e a da amostra.
