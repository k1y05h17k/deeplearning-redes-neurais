# Amostras de folhas (T-035)

Miniaturas JPEG de 128 px usadas pelo notebook-relatório. Geradas por `make samples`
(`src/deeplearning_redes_neurais/samples.py`); `samples.json` traz, para cada miniatura, o caminho da imagem
original no dataset.

- `gallery/`: uma imagem do **treino** por classe (38), sorteada com seed 42.
- `predictions/<run>/`: 8 acertos e 8 erros da **validação** de cada modelo congelado, sorteados com seed 42.
  O teste não é usado.

## Atribuição

Imagens reduzidas do PlantVillage (Hughes e Salathé, 2015; Mohanty, Hughes e Salathé, 2016), fonte
`mohanty/PlantVillage`, revisão `9e97599868962bd0079b8db4b7f1efa9185fa1e7`, licença
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Alteração: redimensionadas para 128 px e
recomprimidas em JPEG. Estas miniaturas são distribuídas sob a mesma licença.
