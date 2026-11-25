# PlantVillage `color`: split agrupado por folha (Gate 4)

Gerado por `make data-split`; não edite à mão. Contagens **medidas** sobre `split-color.csv`.

| Origem | Valor |
|---|---|
| Fonte | `mohanty/PlantVillage` |
| Revisão da fonte | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Licença (declarada) | CC BY-SA 3.0; nomes de arquivo e `leaf_id` vêm da fonte |
| sha256 do manifesto local | `5040093972c0b7ba4ff583cd134941b4c9007f043b7ac721873ac2ff6b9c1b0b` |
| sha256 de `split-color.csv` | `856626bf09a4617baa9af14f1d596faa4db8edc4beabfeb31891688c0e016574` |
| sha256 de `splits.py` | `709eb0fe1284d70cc56e9033b7a145c87131a1354646080b43a59e1c2998e524` |
| sha256 de `leaf_ids.py` | `72e2feae26ded4a9d796f7589bc253482ec69b1f5281ee606f82d8eda7fd69dc` |
| sha256 de `profiling.py` | `3b7325d440659b260448a23512f47aa6f2d1d0173be4924bd18265456b1ca9b3` |
| Versão de `scikit-learn` | 1.9.1 |
| Versão de `numpy` | 2.5.5 |
| Seed | 42 |
| Validação | 3 de 20 partes (`StratifiedGroupKFold`) |

## Tamanho e origem da folha

| Split | Imagens | Grupos | Mapeada | Recuperada | Pelo nome | Fallback |
|---|---|---|---|---|---|---|
| train | 36146 | 12293 | 28121 | 464 | 897 | 6664 |
| val | 6382 | 2173 | 4957 | 84 | 159 | 1182 |
| test | 10709 | 4003 | 8033 | 288 | 308 | 2080 |
| excluded | 1068 | 545 | 0 | 568 | 215 | 285 |

Validação: 15.0% das 42528 imagens que restam do train da fonte. O test é o da fonte, sem alteração.

## Exclusões do train

1068 imagens do train da fonte ficam fora de train e val por terem o mesmo `leaf_id` de uma imagem do test: 285 `fallback` (o mesmo identificador de arquivo, possivelmente a mesma foto), 568 com folha recuperada de `Tomato___Target_Spot`, 215 com folha pelo nome e 0 com folha mapeada. Entre elas, 5 têm o mesmo sha256 de uma imagem do test.

A folha pelo nome também é **inferência**: em nomes como `GHLB2 Leaf 113.4` e `GHLB Leaf 2 Day 16`, o número depois de `Leaf` foi tomado como a folha e o resto como outra foto dela.

A folha recuperada é **inferência**: em `Tomato___Target_Spot` as chaves do mapa da fonte (`com.g_fl N`) não casam com os nomes dos arquivos (`Com.G_TgS_FL N`), e a folha foi atribuída pelo número. A fonte não confirma essa correspondência.

## Interseções

Nenhum `leaf_id` e nenhum sha256 aparece em mais de um split entre train, val e test (verificado a cada geração e nos testes).

Isso **não prova ausência de vazamento**: uma imagem `fallback` não tem folha conhecida (6664 em train, 1182 em val, 2080 em test), e outra foto da mesma folha pode estar em outro split com outro nome (ADR-0005, decisão 6).

Folhas pelo nome com o mesmo prefixo e número em **classes diferentes** e em splits diferentes: 2. A regra separa por classe e as mantém; podem ser a mesma folha, ou seja, **vazamento possível conhecido**.

| Folha | Imagem | Classe | Split |
|---|---|---|---|
| `gh_hl leaf 170` | `GH_HL Leaf 170` | `Tomato___Late_blight` | train |
| `gh_hl leaf 170` | `GH_HL Leaf 170.1` | `Tomato___healthy` | val |
| `gh_hl leaf 173` | `GH_HL Leaf 173.2` | `Tomato___Late_blight` | train |
| `gh_hl leaf 173` | `GH_HL Leaf 173.5` | `Tomato___healthy` | test |

## Classes

| Rótulo | Classe | Train | Val | Test | Excluídas | Val / (train + val) |
|---|---|---|---|---|---|---|
| 0 | Apple___Apple_scab | 426 | 77 | 127 | 0 | 15.3% |
| 1 | Apple___Black_rot | 403 | 72 | 146 | 0 | 15.2% |
| 2 | Apple___Cedar_apple_rust | 187 | 36 | 52 | 0 | 16.1% |
| 3 | Apple___healthy | 1154 | 205 | 286 | 0 | 15.1% |
| 4 | Blueberry___healthy | 1004 | 174 | 324 | 0 | 14.8% |
| 5 | Cherry_(including_sour)___Powdery_mildew | 710 | 123 | 219 | 0 | 14.8% |
| 6 | Cherry_(including_sour)___healthy | 619 | 112 | 123 | 0 | 15.3% |
| 7 | Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot | 326 | 58 | 107 | 22 | 15.1% |
| 8 | Corn_(maize)___Common_rust_ | 829 | 146 | 217 | 0 | 15.0% |
| 9 | Corn_(maize)___Northern_Leaf_Blight | 618 | 110 | 220 | 37 | 15.1% |
| 10 | Corn_(maize)___healthy | 588 | 104 | 250 | 220 | 15.0% |
| 11 | Grape___Black_rot | 864 | 148 | 168 | 0 | 14.6% |
| 12 | Grape___Esca_(Black_Measles) | 935 | 164 | 284 | 0 | 14.9% |
| 13 | Grape___Leaf_blight_(Isariopsis_Leaf_Spot) | 740 | 132 | 204 | 0 | 15.1% |
| 14 | Grape___healthy | 274 | 49 | 100 | 0 | 15.2% |
| 15 | Orange___Haunglongbing_(Citrus_greening) | 3851 | 676 | 980 | 0 | 14.9% |
| 16 | Peach___Bacterial_spot | 1493 | 262 | 542 | 0 | 14.9% |
| 17 | Peach___healthy | 245 | 44 | 71 | 0 | 15.2% |
| 18 | Pepper,_bell___Bacterial_spot | 705 | 126 | 166 | 0 | 15.2% |
| 19 | Pepper,_bell___healthy | 1014 | 181 | 283 | 0 | 15.1% |
| 20 | Potato___Early_blight | 712 | 124 | 164 | 0 | 14.8% |
| 21 | Potato___Late_blight | 668 | 120 | 212 | 0 | 15.2% |
| 22 | Potato___healthy | 104 | 16 | 32 | 0 | 13.3% |
| 23 | Raspberry___healthy | 183 | 26 | 162 | 0 | 12.4% |
| 24 | Soybean___healthy | 3492 | 625 | 973 | 0 | 15.2% |
| 25 | Squash___Powdery_mildew | 1233 | 218 | 378 | 6 | 15.0% |
| 26 | Strawberry___Leaf_scorch | 772 | 137 | 200 | 0 | 15.1% |
| 27 | Strawberry___healthy | 320 | 56 | 80 | 0 | 14.9% |
| 28 | Tomato___Bacterial_spot | 1431 | 260 | 436 | 0 | 15.4% |
| 29 | Tomato___Early_blight | 668 | 117 | 215 | 0 | 14.9% |
| 30 | Tomato___Late_blight | 1183 | 209 | 375 | 142 | 15.0% |
| 31 | Tomato___Leaf_Mold | 664 | 116 | 172 | 0 | 14.9% |
| 32 | Tomato___Septoria_leaf_spot | 1219 | 215 | 337 | 0 | 15.0% |
| 33 | Tomato___Spider_mites Two-spotted_spider_mite | 1156 | 200 | 320 | 0 | 14.7% |
| 34 | Tomato___Target_Spot | 464 | 84 | 288 | 568 | 15.3% |
| 35 | Tomato___Tomato_Yellow_Leaf_Curl_Virus | 3620 | 637 | 1100 | 0 | 15.0% |
| 36 | Tomato___Tomato_mosaic_virus | 262 | 45 | 66 | 0 | 14.7% |
| 37 | Tomato___healthy | 1010 | 178 | 330 | 73 | 15.0% |
