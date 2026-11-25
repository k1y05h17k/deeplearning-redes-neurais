# PlantVillage: caracterização medida (Gate 3)

Gerado por `make data-profile`; não edite à mão. Tudo aqui foi **medido** em 2026-11-22, exceto onde o texto diz que é declarado.

| Origem | Valor |
|---|---|
| Fonte | `mohanty/PlantVillage` |
| Revisão | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| sha256 do manifesto local | `5040093972c0b7ba4ff583cd134941b4c9007f043b7ac721873ac2ff6b9c1b0b` |
| Licença (declarada) | CC BY-SA 3.0 |

## Arquivos e splits da fonte

| Medida | color | grayscale | segmented |
|---|---|---|---|
| Imagens | 54305 | 54305 | 54306 |
| Classes | 38 | 38 | 38 |
| Train da fonte | 43596 | 43203 | 42984 |
| Test da fonte | 10709 | 11102 | 11322 |
| Listadas e ausentes | 0 | 0 | 0 |
| Presentes e não listadas | 0 | 0 | 0 |
| Listadas mais de uma vez | 0 | 0 | 0 |

## Formato

| Medida | color | grayscale | segmented |
|---|---|---|---|
| Formato pelo conteúdo | jpeg: 54304, png: 1 | jpeg: 54304, png: 1 | jpeg: 54306 |
| Extensões | .JPG: 52803, .jpg: 1500, .jpeg: 1, .png: 1 | .JPG: 52803, .jpg: 1500, .jpeg: 1, .png: 1 | .jpg: 54306 |
| Extensão difere do formato | 0 | 0 | 0 |
| Dimensões (LxA) | 256x256: 54305 | 256x256: 54305 | 256x256: 54302, 324x512: 1, 335x512: 1, 466x512: 1, 470x512: 1 |
| Canais | 3: 54304, 4: 1 | 3: 54305 | 3: 54305, 1: 1 |
| Fora de JPEG 256x256 com 3 canais | 1 | 1 | 5 |
| Cabeçalho ilegível | 0 | 0 | 0 |
| Imagens de train decodificadas | 43591 | 34270 | 34278 |
| Imagens de train que não decodificam | 0 | 0 | 0 |

Fora do padrão em `color`:

- `raw/color/Pepper,_bell___healthy/42f083e2-272d-4f83-ad9a-573ee90e50ec___Screen Shot 2015-05-06 at 4.01.13 PM.png (png, 256x256, 4 canais)`

Fora do padrão em `grayscale`:

- `raw/grayscale/Pepper,_bell___healthy/42f083e2-272d-4f83-ad9a-573ee90e50ec___Screen Shot 2015-05-06 at 4.01.13 PM.png (png, 256x256, 3 canais)`

Fora do padrão em `segmented`:

- `raw/segmented/Peach___Bacterial_spot/Rut._Bact.S 3430_final_masked.jpg (jpeg, 466x512, 3 canais)`
- `raw/segmented/Peach___Bacterial_spot/Rutg._Bact.S 1526_final_masked.jpg (jpeg, 324x512, 3 canais)`
- `raw/segmented/Soybean___healthy/b32e4516-9cd7-4226-be52-26f413c97834___RS_HL 3512_final_masked.jpg (jpeg, 256x256, 1 canais)`
- `raw/segmented/Strawberry___Leaf_scorch/RS_L.Scorch 1161_final_masked.jpg (jpeg, 470x512, 3 canais)`
- `raw/segmented/Tomato___Spider_mites Two-spotted_spider_mite/Com.G_SpM_FL 1378_final_masked.jpg (jpeg, 335x512, 3 canais)`

**Nesta execução** não foram decodificados (Gate 8) os arquivos listados no test de cada variante, os de `grayscale` e `segmented` com a mesma classe e o mesmo identificador de uma imagem do test de `color`, nem os de train com o mesmo sha256 de um desses arquivos. Deles só foram lidos o cabeçalho e o hash: a decodificação do teste segue **não medida**. A regra vale por arquivo, não por fotografia: são train em `color`, e por isso decodificadas salvo as exclusões acima, fotografias que são test em outra variante (9084 do test de `grayscale`, 8878 do test de `segmented`, casadas por classe e nome, sem contar as renomeadas).

**Registro de incidente (2026-11-22):** execuções anteriores a esta regra tocaram conteúdo de teste. O rascunho excluía por nome e incluiu 237 arquivos `grayscale` e 413 `segmented` de train com a mesma classe e o mesmo identificador de imagens do test de `color`; 178 dos `segmented` são prováveis versões renomeadas de fotos de teste. As execuções seguintes ainda decodificaram arquivos de train idênticos a um arquivo de test da própria variante (5 em `color`, 5 em `grayscale`, 2 em `segmented`). Só se verificou se decodificam: nada foi guardado nem usado em seleção.

## Classes (`color`)

| Classe | Total | Train | Test | Com folha mapeada |
|---|---|---|---|---|
| Apple___Apple_scab | 630 | 503 | 127 | 100.0% |
| Apple___Black_rot | 621 | 475 | 146 | 100.0% |
| Apple___Cedar_apple_rust | 275 | 223 | 52 | 100.0% |
| Apple___healthy | 1645 | 1359 | 286 | 100.0% |
| Blueberry___healthy | 1502 | 1178 | 324 | 100.0% |
| Cherry_(including_sour)___Powdery_mildew | 1052 | 833 | 219 | 100.0% |
| Cherry_(including_sour)___healthy | 854 | 731 | 123 | 100.0% |
| Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | 513 | 406 | 107 | 0.0% |
| Corn_(maize)___Common_rust_ | 1192 | 975 | 217 | 0.0% |
| Corn_(maize)___Northern_Leaf_Blight | 985 | 765 | 220 | 0.0% |
| Corn_(maize)___healthy | 1162 | 912 | 250 | 0.0% |
| Grape___Black_rot | 1180 | 1012 | 168 | 100.0% |
| Grape___Esca_(Black_Measles) | 1383 | 1099 | 284 | 100.0% |
| Grape___Leaf_blight_(Isariopsis_Leaf_Spot) | 1076 | 872 | 204 | 100.0% |
| Grape___healthy | 423 | 323 | 100 | 0.0% |
| Orange___Haunglongbing_(Citrus_greening) | 5507 | 4527 | 980 | 100.0% |
| Peach___Bacterial_spot | 2297 | 1755 | 542 | 100.0% |
| Peach___healthy | 360 | 289 | 71 | 100.0% |
| Pepper,_bell___Bacterial_spot | 997 | 831 | 166 | 100.0% |
| Pepper,_bell___healthy | 1478 | 1195 | 283 | 99.9% |
| Potato___Early_blight | 1000 | 836 | 164 | 100.0% |
| Potato___Late_blight | 1000 | 788 | 212 | 100.0% |
| Potato___healthy | 152 | 120 | 32 | 100.0% |
| Raspberry___healthy | 371 | 209 | 162 | 100.0% |
| Soybean___healthy | 5090 | 4117 | 973 | 100.0% |
| Squash___Powdery_mildew | 1835 | 1457 | 378 | 0.0% |
| Strawberry___Leaf_scorch | 1109 | 909 | 200 | 70.0% |
| Strawberry___healthy | 456 | 376 | 80 | 100.0% |
| Tomato___Bacterial_spot | 2127 | 1691 | 436 | 100.0% |
| Tomato___Early_blight | 1000 | 785 | 215 | 99.9% |
| Tomato___Late_blight | 1909 | 1534 | 375 | 48.2% |
| Tomato___Leaf_Mold | 952 | 780 | 172 | 100.0% |
| Tomato___Septoria_leaf_spot | 1771 | 1434 | 337 | 56.5% |
| Tomato___Spider_mites Two-spotted_spider_mite | 1676 | 1356 | 320 | 100.0% |
| Tomato___Target_Spot | 1404 | 1116 | 288 | 0.0% |
| Tomato___Tomato_Yellow_Leaf_Curl_Virus | 5357 | 4257 | 1100 | 51.1% |
| Tomato___Tomato_mosaic_virus | 373 | 307 | 66 | 0.0% |
| Tomato___healthy | 1591 | 1261 | 330 | 62.8% |

Desbalanceamento: `color` 36.23 (Orange___Haunglongbing_(Citrus_greening): 5507; Potato___healthy: 152); `grayscale` 36.23 (Orange___Haunglongbing_(Citrus_greening): 5507; Potato___healthy: 152); `segmented` 36.23 (Orange___Haunglongbing_(Citrus_greening): 5507; Potato___healthy: 152).

## Duplicatas exatas (sha256)

| Medida | color | grayscale | segmented |
|---|---|---|---|
| Grupos | 21 | 21 | 21 |
| Arquivos redundantes | 21 | 21 | 21 |
| Grupos só em train | 14 | 16 | 16 |
| Grupos só em test | 2 | 0 | 1 |
| Grupos entre train e test | 5 | 5 | 4 |
| Grupos entre classes | 0 | 0 | 0 |

## Folhas (`leaf_id`)

| Medida | color | grayscale | segmented |
|---|---|---|---|
| Train: mapeadas / fallback | 33078 / 10518 (75.9%) | 32618 / 10585 (75.5%) | 32439 / 10545 (75.5%) |
| Test: mapeadas / fallback | 8033 / 2676 (75.0%) | 8493 / 2609 (76.5%) | 8673 / 2649 (76.6%) |
| Folhas mapeadas | 7593 | 7593 | 7593 |
| Grupos fallback | 12422 | 12422 | 12422 |
| Grupos fallback com várias imagens | 600 | 600 | 600 |
| Folhas mapeadas em train e test | 0 (0 + 0 imagens) | 0 (0 + 0 imagens) | 0 (0 + 0 imagens) |
| Grupos fallback em train e test | 227 (290 + 243 imagens) | 220 (289 + 234 imagens) | 213 (284 + 225 imagens) |
| Imagens cuja folha cita outra classe | 621 | 621 | 621 |
| Folhas mapeadas com várias classes | 0 | 0 | 0 |

O `leaf_id` vem de uma reimplementação da regra publicada pela fonte, lida como texto e não executada; não há teste que compare as duas saídas.

O `leaf-map` tem 40328 chaves (2172 com mais de uma sugestão). Chaves que nenhuma imagem `color` usa, pela classe citada no mapa: Tomato___Target_Spot: 1404, Cherry_(including_sour)___healthy: 21, Tomato___Tomato_Yellow_Leaf_Curl_Virus: 2, Apple___Cedar_apple_rust: 1, Apple___healthy: 1, Grape___Esca_(Black_Measles): 1, Orange___Haunglongbing_(Citrus_greening): 1, Peach___healthy: 1, Soybean___healthy: 1, Tomato___Bacterial_spot: 1, Tomato___Early_blight: 1, Tomato___healthy: 1.

Uma imagem `fallback` não tem folha conhecida: imagens da mesma folha podem estar em splits diferentes sem que isso apareça aqui. Por isso **não se afirma ausência de vazamento**, nem na split da fonte (ADR-0005, decisão 6).

## Mesma fotografia em variantes diferentes

`color` e `grayscale`: 54305 fotografias casadas por classe e nome; 0 só em `color` e 0 só em `grayscale` por esse critério. Contagens por classe e identificador que diferem de `color` (+ = a mais em `grayscale`): -.

| Split (color / grayscale) | Fotografias |
|---|---|
| color test / grayscale test | 2018 |
| color test / grayscale train | 8691 |
| color train / grayscale test | 9084 |
| color train / grayscale train | 34512 |

`color` e `segmented`: 53109 fotografias casadas por classe e nome; 1196 só em `color` e 1197 só em `segmented` por esse critério. Contagens por classe e identificador que diferem de `color` (+ = a mais em `segmented`): Grape___Esca_(Black_Measles)/fam_b.msls 4430: 1, Tomato___Late_blight/ghlb leaf 10 day 6: 1, Tomato___Late_blight/ghlb leaf 10 day 6.jpeg: -1.

| Split (color / segmented) | Fotografias |
|---|---|
| color test / segmented test | 2199 |
| color test / segmented train | 8291 |
| color train / segmented test | 8878 |
| color train / segmented train | 33741 |

As splits da fonte diferem entre variantes: a mesma fotografia pode estar em test numa variante e em train em outra. Comparar variantes (E9) exige uma split única por fotografia.
