"""Build and check the versioned split of the PlantVillage `color` images (T-020, ADR-0005).

The source's test split is kept as published. Train images that share a leaf identifier or the
exact bytes with a test image are excluded, and validation is drawn from the remaining train images
by leaf. Only paths, names, labels and recorded hashes are used: no image is opened here.

Usage: python -m deeplearning_redes_neurais.splits build <dataset> <manifest> > split.csv
       python -m deeplearning_redes_neurais.splits report <split.csv> <manifest> > split.md
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from typing import NamedTuple, TextIO

from deeplearning_redes_neurais import leaf_ids, profiling
from deeplearning_redes_neurais.ingest import REPO_ID, REVISION
from deeplearning_redes_neurais.leaf_ids import LeafMap, image_identifier, is_fallback, leaf_id
from deeplearning_redes_neurais.profiling import read_split

SEED = 42
# 3 of 20 folds: 15% of the train images that remain.
FOLDS = 20
VALIDATION_FOLDS = 3
TRAIN, VAL, TEST, EXCLUDED = "train", "val", "test", "excluded"
USED = (TRAIN, VAL, TEST)
TARGET_SPOT = "Tomato___Target_Spot"
_TARGET_SPOT_FILE, _TARGET_SPOT_KEY = "com.g_tgs_fl ", "com.g_fl "
# "GHLB2 Leaf 113.4" and "GHLB Leaf 2 Day 16" are photographs of leaves 113 and 2.
_NAMED_LEAF = re.compile(r".+ leaf \d+")


class SplitError(ValueError):
    """The split would break a guarantee of ADR-0005."""


class Row(NamedTuple):
    path: str
    class_name: str
    label: int
    leaf_id: str
    leaf_source: str  # mapped (source rule), recovered or named (both inferred), or fallback
    split: str
    sha256: str


def resolve_leaf(path: str, leaf_map: LeafMap) -> tuple[str, str]:
    """Return (leaf id, origin), extending the source's rule where it finds no leaf.

    - recovered: the source's keys for Target_Spot (`com.g_fl N`) do not match its file names
      (`Com.G_TgS_FL N`). The numbers correspond one to one, so the leaf is inferred from them.
    - named: the file name itself numbers the leaf; what follows the number (".k", "Day D") is
      taken as another photograph of it. Leaves of different classes are kept apart.
    """
    parts = PurePosixPath(path)
    name = parts.parent.name
    identifier = leaf_id(parts.name, name, leaf_map)
    if not is_fallback(identifier):
        return identifier, "mapped"
    key = image_identifier(parts.name).lower()
    if name == TARGET_SPOT and key.startswith(_TARGET_SPOT_FILE):
        suggestions = leaf_map.get(_TARGET_SPOT_KEY + key.removeprefix(_TARGET_SPOT_FILE), ())
        if len(suggestions) == 1 and suggestions[0].startswith(f"{TARGET_SPOT}:::"):
            return suggestions[0], "recovered"
    if match := _NAMED_LEAF.match(" ".join(key.split())):
        return f"named_{name}/{match[0]}", "named"
    return identifier, "fallback"


def validation_indices(labels: Sequence[int], groups: Sequence[str]) -> set[int]:
    from sklearn.model_selection import StratifiedGroupKFold

    folds = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    chosen: set[int] = set()
    for number, (_, held_out) in enumerate(folds.split([[0]] * len(labels), labels, groups)):
        if number < VALIDATION_FOLDS:
            chosen.update(int(index) for index in held_out)
    return chosen


def build(dataset: Path, manifest: Path) -> list[Row]:
    prefix = f"plantvillage/{dataset.name}/"
    hashes = {
        entry["path"].removeprefix(prefix): entry["sha256"]
        for entry in json.loads(manifest.read_bytes())["files"]
        if entry["path"].startswith(f"{prefix}raw/color/")
    }
    leaf_map = json.loads((dataset / "leaf_grouping" / "leaf-map.json").read_text("utf-8"))
    listed = {split: sorted(read_split(dataset, "color", split)) for split in (TRAIN, TEST)}
    paths = listed[TRAIN] + listed[TEST]
    if len(set(paths)) != len(paths) or set(paths) != hashes.keys():
        raise SplitError("the source's split lists and the manifest do not cover the same images")

    leaves = {path: resolve_leaf(path, leaf_map) for path in paths}
    names = sorted({PurePosixPath(path).parent.name for path in paths})
    labels = {name: index for index, name in enumerate(names)}
    test_leaves = {leaves[path][0] for path in listed[TEST]}
    test_hashes = {hashes[path] for path in listed[TEST]}

    split_of = dict.fromkeys(listed[TEST], TEST)
    candidates = []
    for path in listed[TRAIN]:
        if leaves[path][0] in test_leaves or hashes[path] in test_hashes:
            split_of[path] = EXCLUDED
        else:
            candidates.append(path)
    validation = validation_indices(
        [labels[PurePosixPath(path).parent.name] for path in candidates],
        [leaves[path][0] for path in candidates],
    )
    for index, path in enumerate(candidates):
        split_of[path] = VAL if index in validation else TRAIN

    rows = []
    for path in sorted(paths):
        name = PurePosixPath(path).parent.name
        rows.append(Row(path, name, labels[name], *leaves[path], split_of[path], hashes[path]))
    check(rows)
    return rows


def check(rows: Iterable[Row]) -> None:
    """Fail unless every path is unique and no leaf or content is shared between used splits."""
    paths: Counter[str] = Counter()
    labels: dict[str, set[int]] = defaultdict(set)
    places: dict[str, dict[str, set[str]]] = {
        "leaf_id": defaultdict(set),
        "sha256": defaultdict(set),
    }
    for row in rows:
        if row.split not in (*USED, EXCLUDED):
            raise SplitError(f"unknown split {row.split!r}")
        paths[row.path] += 1
        labels[row.class_name].add(row.label)
        if row.split in USED:
            places["leaf_id"][row.leaf_id].add(row.split)
            places["sha256"][row.sha256].add(row.split)
    if repeated := [path for path, count in paths.items() if count > 1]:
        raise SplitError(f"repeated paths: {repeated[:3]}")
    if [index for name in sorted(labels) for index in labels[name]] != list(range(len(labels))):
        raise SplitError("labels are not the positions of the sorted class names")
    for kind, seen in places.items():
        if shared := sorted(key for key, splits in seen.items() if len(splits) > 1):
            raise SplitError(f"{len(shared)} {kind} in more than one split: {shared[:3]}")


def write_csv(rows: Iterable[Row], stream: TextIO) -> None:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(Row._fields)
    writer.writerows(rows)


def read_csv(path: Path) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, ())) != Row._fields:
            raise SplitError(f"unexpected header in {path}")
        return [
            Row(path, name, int(label), leaf, source, split, sha256)
            for path, name, label, leaf, source, split, sha256 in reader
        ]


def repeated_names(rows: Iterable[Row]) -> list[list[Row]]:
    """Named leaves whose prefix and number appear in several used splits, in other classes.

    The class is part of a named leaf id, so `check` keeps these apart; they may be the same leaf.
    """
    groups: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        if row.leaf_source == "named" and row.split in USED:
            groups[row.leaf_id.partition("/")[2]].append(row)
    return [g for _, g in sorted(groups.items()) if len({row.split for row in g}) > 1]


def _table(header: list[str], rows: Iterable[Iterable[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "-"


def render(rows: Sequence[Row], csv_sha256: str, manifest_sha256: str) -> str:
    check(rows)
    order = (TRAIN, VAL, TEST, EXCLUDED)
    sizes = Counter(row.split for row in rows)
    sources = Counter((row.split, row.leaf_source) for row in rows)
    leaves = {s: len({r.leaf_id for r in rows if r.split == s}) for s in order}
    per_class: dict[str, Counter[str]] = defaultdict(Counter)
    test_hashes = {row.sha256 for row in rows if row.split == TEST}
    identical = 0
    for row in rows:
        per_class[row.class_name][row.split] += 1
        identical += row.split == EXCLUDED and row.sha256 in test_hashes
    code = {
        Path(str(module)).name: hashlib.sha256(Path(str(module)).read_bytes()).hexdigest()
        for module in (__file__, leaf_ids.__file__, profiling.__file__)
    }
    repeated = repeated_names(rows)
    kept = sizes[TRAIN] + sizes[VAL]
    fallback = {s: sources[s, "fallback"] for s in USED}
    sections = [
        "# PlantVillage `color`: split agrupado por folha (Gate 4)",
        "Gerado por `make data-split`; não edite à mão. Contagens **medidas** sobre"
        " `split-color.csv`.",
        _table(
            ["Origem", "Valor"],
            [
                ["Fonte", f"`{REPO_ID}`"],
                ["Revisão da fonte", f"`{REVISION}`"],
                ["Licença (declarada)", "CC BY-SA 3.0; nomes de arquivo e `leaf_id` vêm da fonte"],
                ["sha256 do manifesto local", f"`{manifest_sha256}`"],
                ["sha256 de `split-color.csv`", f"`{csv_sha256}`"],
                *([f"sha256 de `{name}`", f"`{digest}`"] for name, digest in code.items()),
                *([f"Versão de `{n}`", version(n)] for n in ("scikit-learn", "numpy")),
                ["Seed", SEED],
                ["Validação", f"{VALIDATION_FOLDS} de {FOLDS} partes (`StratifiedGroupKFold`)"],
            ],
        ),
        "## Tamanho e origem da folha",
        _table(
            ["Split", "Imagens", "Grupos", "Mapeada", "Recuperada", "Pelo nome", "Fallback"],
            (
                [
                    split,
                    sizes[split],
                    leaves[split],
                    *(sources[split, s] for s in ("mapped", "recovered", "named", "fallback")),
                ]
                for split in order
            ),
        ),
        f"Validação: {_percent(sizes[VAL], kept)} das {kept} imagens que restam do train da fonte."
        " O test é o da fonte, sem alteração.",
        "## Exclusões do train",
        f"{sizes[EXCLUDED]} imagens do train da fonte ficam fora de train e val por terem o mesmo"
        f" `leaf_id` de uma imagem do test: {sources[EXCLUDED, 'fallback']} `fallback` (o mesmo"
        " identificador de arquivo, possivelmente a mesma foto),"
        f" {sources[EXCLUDED, 'recovered']} com folha recuperada de `{TARGET_SPOT}`,"
        f" {sources[EXCLUDED, 'named']} com folha pelo nome e"
        f" {sources[EXCLUDED, 'mapped']} com folha mapeada. Entre elas, {identical} têm o mesmo"
        " sha256 de uma imagem do test.",
        "A folha pelo nome também é **inferência**: em nomes como `GHLB2 Leaf 113.4` e"
        " `GHLB Leaf 2 Day 16`, o número depois de `Leaf` foi tomado como a folha e o resto como"
        " outra foto dela.",
        f"A folha recuperada é **inferência**: em `{TARGET_SPOT}` as chaves do mapa da fonte"
        " (`com.g_fl N`) não casam com os nomes dos arquivos (`Com.G_TgS_FL N`), e a folha foi"
        " atribuída pelo número. A fonte não confirma essa correspondência.",
        "## Interseções",
        "Nenhum `leaf_id` e nenhum sha256 aparece em mais de um split entre train, val e test"
        " (verificado a cada geração e nos testes).",
        "Isso **não prova ausência de vazamento**: uma imagem `fallback` não tem folha conhecida"
        f" ({', '.join(f'{fallback[s]} em {s}' for s in USED)}), e outra foto da mesma folha pode"
        " estar em outro split com outro nome (ADR-0005, decisão 6).",
        "Folhas pelo nome com o mesmo prefixo e número em **classes diferentes** e em splits"
        f" diferentes: {len(repeated)}. A regra separa por classe e as mantém; podem ser a mesma"
        " folha, ou seja, **vazamento possível conhecido**.",
        *(
            [
                _table(
                    ["Folha", "Imagem", "Classe", "Split"],
                    (
                        [
                            f"`{row.leaf_id.partition('/')[2]}`",
                            f"`{image_identifier(PurePosixPath(row.path).name)}`",
                            f"`{row.class_name}`",
                            row.split,
                        ]
                        for group in repeated
                        for row in group
                    ),
                )
            ]
            if repeated
            else []
        ),
        "## Classes",
        _table(
            ["Rótulo", "Classe", "Train", "Val", "Test", "Excluídas", "Val / (train + val)"],
            (
                [
                    label,
                    name,
                    *(counts[split] for split in order),
                    _percent(counts[VAL], counts[TRAIN] + counts[VAL]),
                ]
                for label, (name, counts) in enumerate(sorted(per_class.items()))
            ),
        ),
    ]
    return "\n\n".join(sections) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("build")
    run.add_argument("dataset", type=Path)
    run.add_argument("manifest", type=Path)
    report = commands.add_parser("report")
    report.add_argument("split", type=Path)
    report.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    if args.command == "report":
        digests = [
            hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.split, args.manifest)
        ]
        sys.stdout.write(render(read_csv(args.split), *digests))
        return 0
    if args.dataset.name != REVISION:
        parser.error(f"the dataset directory must be the pinned revision {REVISION}")
    write_csv(build(args.dataset, args.manifest), sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
