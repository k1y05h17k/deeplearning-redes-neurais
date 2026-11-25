"""Measure the ingested PlantVillage dataset (T-019, Gate 3).

Pixels of the source's test split are not decoded before Gate 8 (ADR-0005). The rule works on files:
it skips the files listed in the test split of each variant, the grayscale and segmented files whose
class and identifier match a color test image, and the train files identical to any of these. They
are only hashed (by the manifest) and read for header fields.

Usage: python -m deeplearning_redes_neurais.profiling measure <dataset> <manifest> > profile.json
       python -m deeplearning_redes_neurais.profiling render <profile.json> > report.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

from deeplearning_redes_neurais.ingest import REPO_ID, REVISION
from deeplearning_redes_neurais.leaf_ids import LeafMap, image_identifier, is_fallback, leaf_id

VARIANTS = ("color", "grayscale", "segmented")
SPLITS = ("train", "test")
_SOF_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
_PNG_COLOR_TYPES = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}

Json = dict[str, Any]
Decoder = Callable[[bytes], bool]


def read_header(data: bytes) -> tuple[str, int, int, int]:
    """Return (format, width, height, channels) from a JPEG or PNG header, without decoding."""
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 26:
        width, height, _, color = struct.unpack(">IIBB", data[16:26])
        return "png", width, height, _PNG_COLOR_TYPES[color]
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("not a JPEG or PNG file")
    position = 2
    while position + 4 <= len(data):
        if data[position] != 0xFF:
            raise ValueError("broken JPEG marker")
        marker = data[position + 1]
        if marker == 0xFF:  # fill byte
            position += 1
            continue
        if marker in _SOF_MARKERS and position + 10 <= len(data):
            height, width, channels = struct.unpack(">HHB", data[position + 5 : position + 10])
            return "jpeg", width, height, channels
        (length,) = struct.unpack(">H", data[position + 2 : position + 4])
        if length < 2 or marker == 0xDA:
            break
        position += 2 + length
    raise ValueError("JPEG without frame header")


def tf_decoder() -> Decoder:
    import tensorflow as tf

    from deeplearning_redes_neurais.device import select_device

    select_device(force_cpu=True)

    def decodes(data: bytes) -> bool:
        try:
            tf.io.decode_image(data, expand_animations=False)
        except tf.errors.InvalidArgumentError:
            return False
        return True

    return decodes


def base_key(path: str) -> str:
    """Identify one photograph across variants: class plus file stem."""
    parts = PurePosixPath(path)
    return f"{parts.parent.name}/{parts.stem.removesuffix('_final_masked')}"


def identifier_key(path: str) -> str:
    """Class plus the source's identifier: survives renames, but may join several photographs."""
    return f"{_class_of(path)}/{image_identifier(PurePosixPath(path).name).lower()}"


def read_split(dataset: Path, variant: str, split: str) -> list[str]:
    text = (dataset / "splits" / f"{variant}_{split}.txt").read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line.strip()]


def _sorted_counter(counter: Counter[str]) -> dict[str, int]:
    return dict(sorted(counter.items(), key=lambda item: (-item[1], item[0])))


def _class_of(path: str) -> str:
    return PurePosixPath(path).parent.name


def _duplicates(split_of: dict[str, str], hashes: dict[str, str]) -> Json:
    groups: dict[str, list[str]] = defaultdict(list)
    for path in split_of:
        groups[hashes[path]].append(path)
    repeated = [sorted(paths) for paths in groups.values() if len(paths) > 1]
    cross_split = [g for g in repeated if len({split_of[p] for p in g}) > 1]
    cross_class = [g for g in repeated if len({_class_of(p) for p in g}) > 1]
    return {
        "groups": len(repeated),
        "redundant_files": sum(len(g) - 1 for g in repeated),
        "groups_across_splits": sorted(cross_split),
        "groups_across_classes": sorted(cross_class),
        "groups_within_train": sum({split_of[p] for p in g} == {"train"} for g in repeated),
        "groups_within_test": sum({split_of[p] for p in g} == {"test"} for g in repeated),
    }


def _leaves(split_of: dict[str, str], leaf_map: LeafMap) -> Json:
    coverage: dict[str, Counter[str]] = {s: Counter() for s in SPLITS}
    by_class: dict[str, Counter[str]] = defaultdict(Counter)
    splits: dict[str, set[str]] = defaultdict(set)
    classes: dict[str, set[str]] = defaultdict(set)
    members: dict[str, Counter[str]] = defaultdict(Counter)
    mismatched = 0
    for path, split in split_of.items():
        name = _class_of(path)
        identifier = leaf_id(PurePosixPath(path).name, name, leaf_map)
        kind = "fallback" if is_fallback(identifier) else "mapped"
        coverage[split][kind] += 1
        by_class[name][kind] += 1
        splits[identifier].add(split)
        classes[identifier].add(name)
        members[identifier][split] += 1
        mismatched += kind == "mapped" and not identifier.startswith(f"{name}:::")

    def shared(fallback: bool) -> Json:
        ids = [i for i, s in splits.items() if len(s) > 1 and is_fallback(i) == fallback]
        return {
            "groups": len(ids),
            "train_images": sum(members[i]["train"] for i in ids),
            "test_images": sum(members[i]["test"] for i in ids),
            "group_ids": sorted(ids),
        }

    mapped = [i for i in splits if not is_fallback(i)]
    sizes = Counter(sum(members[i].values()) for i in mapped)
    return {
        "coverage": {s: dict(sorted(c.items())) for s, c in coverage.items()},
        "coverage_by_class": {n: dict(sorted(c.items())) for n, c in sorted(by_class.items())},
        "mapped_leaves": len(mapped),
        "fallback_groups": len(splits) - len(mapped),
        "fallback_groups_with_several_images": sum(
            sum(members[i].values()) > 1 for i in splits if is_fallback(i)
        ),
        "images_per_mapped_leaf": {str(k): v for k, v in sorted(sizes.items())},
        "mapped_images_whose_leaf_names_another_class": mismatched,
        "mapped_leaves_with_several_classes": sum(len(classes[i]) > 1 for i in mapped),
        "mapped_leaves_in_train_and_test": shared(False),
        "fallback_groups_in_train_and_test": shared(True),
    }


def _unused_keys(paths: Iterable[str], leaf_map: LeafMap) -> dict[str, int]:
    """Count, per class named in the map, the keys that match no image: mapping lost by naming."""
    used = {image_identifier(PurePosixPath(path).name).lower() for path in paths}
    return _sorted_counter(
        Counter(
            suggestion.split(":::")[0]
            for key, suggestions in leaf_map.items()
            if key not in used
            for suggestion in suggestions
        )
    )


def profile_variant(
    dataset: Path,
    variant: str,
    hashes: dict[str, str],
    leaf_map: LeafMap,
    no_decode: frozenset[str],
    decodes: Decoder,
) -> tuple[Json, dict[str, str]]:
    listed = {split: read_split(dataset, variant, split) for split in SPLITS}
    occurrences = Counter(path for paths in listed.values() for path in paths)
    prefix = f"raw/{variant}/"
    present = {path for path in hashes if path.startswith(prefix)}
    split_of = {p: s for s, paths in listed.items() for p in paths if p in present}
    protected = {
        hashes[p] for p in present if split_of.get(p) == "test" or identifier_key(p) in no_decode
    }

    formats: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    channels: Counter[str] = Counter()
    bad_headers: list[str] = []
    undecodable: list[str] = []
    mislabelled: list[str] = []
    unusual: list[str] = []
    decoded = 0
    for path in sorted(present):
        data = (dataset / path).read_bytes()
        try:
            kind, width, height, depth = read_header(data)
        except (ValueError, KeyError, struct.error):
            bad_headers.append(path)
            continue
        formats[kind] += 1
        sizes[f"{width}x{height}"] += 1
        channels[str(depth)] += 1
        if (kind, width, height, depth) != ("jpeg", 256, 256, 3):
            unusual.append(f"{path} ({kind}, {width}x{height}, {depth} canais)")
        if (kind == "png") != path.lower().endswith(".png"):
            mislabelled.append(path)
        if split_of.get(path) == "train" and hashes[path] not in protected:
            decoded += 1
            if not decodes(data):
                undecodable.append(path)

    per_class = Counter(_class_of(path) for path in present)
    counts = sorted(per_class.items(), key=lambda item: (item[1], item[0]))
    smallest, largest = counts[0], counts[-1]
    report: Json = {
        "files": len(present),
        "classes": len(per_class),
        "images_per_split": {s: sum(v == s for v in split_of.values()) for s in SPLITS},
        "images_per_class": {
            name: {
                "total": per_class[name],
                **{s: sum(split_of.get(p) == s for p in members) for s in SPLITS},
            }
            for name, members in sorted(_by_class(present).items())
        },
        "listed_but_missing": sorted(set(occurrences) - present),
        "present_but_unlisted": sorted(present - set(occurrences)),
        "listed_more_than_once": sorted(p for p, n in occurrences.items() if n > 1),
        "formats": _sorted_counter(formats),
        "extensions": _sorted_counter(Counter(PurePosixPath(p).suffix for p in present)),
        "extension_differs_from_format": mislabelled,
        "dimensions": _sorted_counter(sizes),
        "channels": _sorted_counter(channels),
        "not_256x256_rgb_jpeg": unusual,
        "unreadable_headers": bad_headers,
        "decoded_train_images": decoded,
        "undecodable_train_images": undecodable,
        "imbalance": {
            "largest": list(largest),
            "smallest": list(smallest),
            "ratio": round(largest[1] / smallest[1], 2),
        },
        "duplicates": _duplicates(split_of, hashes),
        "leaves": _leaves(split_of, leaf_map),
    }
    return report, split_of


def _by_class(paths: Iterable[str]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        groups[_class_of(path)].append(path)
    return groups


def _identifiers(paths: Iterable[str]) -> Counter[str]:
    return Counter(identifier_key(path) for path in paths)


def _across_variants(splits: dict[str, dict[str, str]]) -> Json:
    """Compare each variant with `color`: same photographs, same split?"""
    keys = {v: {base_key(p): s for p, s in split_of.items()} for v, split_of in splits.items()}
    result: Json = {}
    for variant in VARIANTS[1:]:
        common = keys["color"].keys() & keys[variant].keys()
        moves = Counter(f"color {keys['color'][k]} / {variant} {keys[variant][k]}" for k in common)
        surplus = _identifiers(splits[variant])
        surplus.subtract(_identifiers(splits["color"]))
        result[variant] = {
            "identifier_count_differences": {k: n for k, n in sorted(surplus.items()) if n},
            "photographs_in_both": len(common),
            "split_pairs": dict(sorted(moves.items())),
            "only_in_color": sorted(keys["color"].keys() - keys[variant].keys()),
            f"only_in_{variant}": sorted(keys[variant].keys() - keys["color"].keys()),
        }
    return result


def measure(dataset: Path, manifest: Path, decodes: Decoder) -> Json:
    raw = manifest.read_bytes()
    prefix = f"plantvillage/{dataset.name}/"
    hashes = {
        entry["path"].removeprefix(prefix): entry["sha256"]
        for entry in json.loads(raw)["files"]
        if entry["path"].startswith(prefix)
    }
    leaf_map = json.loads((dataset / "leaf_grouping" / "leaf-map.json").read_text("utf-8"))
    # Some files are renamed between variants (color without the UUID prefix), so the exclusion
    # uses the identifier, which may skip extra images. It relies on the source's naming: a color
    # test photograph renamed to another identifier with other bytes would not be recognised.
    color_test = frozenset(identifier_key(p) for p in read_split(dataset, "color", "test"))
    variants: Json = {}
    splits: dict[str, dict[str, str]] = {}
    for variant in VARIANTS:
        print(f"profiling {variant}...", file=sys.stderr)
        variants[variant], splits[variant] = profile_variant(
            dataset,
            variant,
            hashes,
            leaf_map,
            frozenset() if variant == "color" else color_test,
            decodes,
        )
    return {
        "kind": "measured",
        "measured_at": datetime.now(UTC).strftime("%Y-%m-%d"),
        "command": "make data-profile",
        "source": {"repo_id": REPO_ID, "revision": dataset.name},
        "raw_manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "leaf_map": {
            "keys": len(leaf_map),
            "keys_with_several_suggestions": sum(len(v) > 1 for v in leaf_map.values()),
            "keys_no_color_image_uses": _unused_keys(splits["color"], leaf_map),
        },
        "variants": variants,
        "across_variants": _across_variants(splits),
    }


def _table(header: list[str], rows: Iterable[list[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "-"


def _inline(values: dict[str, int]) -> str:
    return ", ".join(f"{key}: {count}" for key, count in values.items()) or "-"


def render(profile: Json) -> str:
    """Render the Portuguese report from a measured profile.

    The only numbers not taken from the profile are those of the recorded Gate 8 incident.
    """
    variants: Json = profile["variants"]
    seen_in_color = ", ".join(
        f"{info['split_pairs'].get(f'color train / {name} test', 0)} do test de `{name}`"
        for name, info in profile["across_variants"].items()
    )
    header = ["Medida", *variants]

    def row(label: str, get: Callable[[Json], object]) -> list[object]:
        return [label, *(get(v) for v in variants.values())]

    def coverage(split: str) -> Callable[[Json], object]:
        def cell(variant: Json) -> str:
            counts = variant["leaves"]["coverage"][split]
            mapped, fallback = counts.get("mapped", 0), counts.get("fallback", 0)
            return f"{mapped} / {fallback} ({_percent(mapped, mapped + fallback)})"

        return cell

    def shared(kind: str) -> Callable[[Json], object]:
        def cell(variant: Json) -> str:
            info = variant["leaves"][f"{kind}_in_train_and_test"]
            return f"{info['groups']} ({info['train_images']} + {info['test_images']} imagens)"

        return cell

    def size(key: str) -> Callable[[Json], object]:
        return lambda variant: len(variant[key])

    sections = [
        "# PlantVillage: caracterização medida (Gate 3)",
        f"Gerado por `{profile['command']}`; não edite à mão. Tudo aqui foi **medido** em"
        f" {profile['measured_at']}, exceto onde o texto diz que é declarado.",
        _table(
            ["Origem", "Valor"],
            [
                ["Fonte", f"`{profile['source']['repo_id']}`"],
                ["Revisão", f"`{profile['source']['revision']}`"],
                ["sha256 do manifesto local", f"`{profile['raw_manifest_sha256']}`"],
                ["Licença (declarada)", "CC BY-SA 3.0"],
            ],
        ),
        "## Arquivos e splits da fonte",
        _table(
            header,
            [
                row("Imagens", lambda v: v["files"]),
                row("Classes", lambda v: v["classes"]),
                row("Train da fonte", lambda v: v["images_per_split"]["train"]),
                row("Test da fonte", lambda v: v["images_per_split"]["test"]),
                row("Listadas e ausentes", size("listed_but_missing")),
                row("Presentes e não listadas", size("present_but_unlisted")),
                row("Listadas mais de uma vez", size("listed_more_than_once")),
            ],
        ),
        "## Formato",
        _table(
            header,
            [
                row("Formato pelo conteúdo", lambda v: _inline(v["formats"])),
                row("Extensões", lambda v: _inline(v["extensions"])),
                row("Extensão difere do formato", size("extension_differs_from_format")),
                row("Dimensões (LxA)", lambda v: _inline(v["dimensions"])),
                row("Canais", lambda v: _inline(v["channels"])),
                row("Fora de JPEG 256x256 com 3 canais", size("not_256x256_rgb_jpeg")),
                row("Cabeçalho ilegível", size("unreadable_headers")),
                row("Imagens de train decodificadas", lambda v: v["decoded_train_images"]),
                row("Imagens de train que não decodificam", size("undecodable_train_images")),
            ],
        ),
        *(
            f"Fora do padrão em `{name}`:\n\n"
            + "\n".join(f"- `{entry}`" for entry in v["not_256x256_rgb_jpeg"])
            for name, v in variants.items()
            if v["not_256x256_rgb_jpeg"]
        ),
        "**Nesta execução** não foram decodificados (Gate 8) os arquivos listados no test de cada"
        " variante, os de `grayscale` e `segmented` com a mesma classe e o mesmo identificador de"
        " uma imagem do test de `color`, nem os de train com o mesmo sha256 de um desses arquivos."
        " Deles só foram lidos o cabeçalho e o hash: a decodificação do teste segue **não medida**."
        " A regra vale por arquivo, não por fotografia: são train em `color`, e por isso"
        " decodificadas salvo as exclusões acima, fotografias que são test em outra variante"
        f" ({seen_in_color}, casadas por classe e nome, sem contar as renomeadas).",
        "**Registro de incidente (2026-11-22):** execuções anteriores a esta regra tocaram conteúdo"
        " de teste. O rascunho excluía por nome e incluiu 237 arquivos `grayscale` e 413"
        " `segmented` de train com a mesma classe e o mesmo identificador de imagens do test de"
        " `color`; 178 dos `segmented` são prováveis versões renomeadas de fotos de teste. As"
        " execuções seguintes ainda decodificaram arquivos de train idênticos a um arquivo de test"
        " da própria variante (5 em `color`, 5 em `grayscale`, 2 em `segmented`). Só se verificou"
        " se decodificam: nada foi guardado nem usado em seleção.",
        "## Classes (`color`)",
        _table(
            ["Classe", "Total", "Train", "Test", "Com folha mapeada"],
            (
                [
                    name,
                    n["total"],
                    n["train"],
                    n["test"],
                    _percent(
                        variants["color"]["leaves"]["coverage_by_class"][name].get("mapped", 0),
                        n["total"],
                    ),
                ]
                for name, n in variants["color"]["images_per_class"].items()
            ),
        ),
        "Desbalanceamento: "
        + "; ".join(
            f"`{name}` {v['imbalance']['ratio']} ({v['imbalance']['largest'][0]}:"
            f" {v['imbalance']['largest'][1]}; {v['imbalance']['smallest'][0]}:"
            f" {v['imbalance']['smallest'][1]})"
            for name, v in variants.items()
        )
        + ".",
        "## Duplicatas exatas (sha256)",
        _table(
            header,
            [
                row("Grupos", lambda v: v["duplicates"]["groups"]),
                row("Arquivos redundantes", lambda v: v["duplicates"]["redundant_files"]),
                row("Grupos só em train", lambda v: v["duplicates"]["groups_within_train"]),
                row("Grupos só em test", lambda v: v["duplicates"]["groups_within_test"]),
                row(
                    "Grupos entre train e test",
                    lambda v: len(v["duplicates"]["groups_across_splits"]),
                ),
                row(
                    "Grupos entre classes",
                    lambda v: len(v["duplicates"]["groups_across_classes"]),
                ),
            ],
        ),
        "## Folhas (`leaf_id`)",
        _table(
            header,
            [
                row("Train: mapeadas / fallback", coverage("train")),
                row("Test: mapeadas / fallback", coverage("test")),
                row("Folhas mapeadas", lambda v: v["leaves"]["mapped_leaves"]),
                row("Grupos fallback", lambda v: v["leaves"]["fallback_groups"]),
                row(
                    "Grupos fallback com várias imagens",
                    lambda v: v["leaves"]["fallback_groups_with_several_images"],
                ),
                row("Folhas mapeadas em train e test", shared("mapped_leaves")),
                row("Grupos fallback em train e test", shared("fallback_groups")),
                row(
                    "Imagens cuja folha cita outra classe",
                    lambda v: v["leaves"]["mapped_images_whose_leaf_names_another_class"],
                ),
                row(
                    "Folhas mapeadas com várias classes",
                    lambda v: v["leaves"]["mapped_leaves_with_several_classes"],
                ),
            ],
        ),
        "O `leaf_id` vem de uma reimplementação da regra publicada pela fonte, lida como texto e"
        " não executada; não há teste que compare as duas saídas.",
        f"O `leaf-map` tem {profile['leaf_map']['keys']} chaves"
        f" ({profile['leaf_map']['keys_with_several_suggestions']} com mais de uma sugestão)."
        " Chaves que nenhuma imagem `color` usa, pela classe citada no mapa:"
        f" {_inline(profile['leaf_map']['keys_no_color_image_uses'])}.",
        "Uma imagem `fallback` não tem folha conhecida: imagens da mesma folha podem estar em"
        " splits diferentes sem que isso apareça aqui. Por isso **não se afirma ausência de"
        " vazamento**, nem na split da fonte (ADR-0005, decisão 6).",
        "## Mesma fotografia em variantes diferentes",
        *(
            f"`color` e `{name}`: {info['photographs_in_both']} fotografias casadas por classe e"
            f" nome; {len(info['only_in_color'])} só em `color` e"
            f" {len(info['only_in_' + name])} só em `{name}` por esse critério. Contagens"
            f" por classe e identificador que diferem de `color` (+ = a mais em `{name}`):"
            f" {_inline(info['identifier_count_differences'])}.\n\n"
            + _table(
                ["Split (color / " + name + ")", "Fotografias"],
                map(list, info["split_pairs"].items()),
            )
            for name, info in profile["across_variants"].items()
        ),
        "As splits da fonte diferem entre variantes: a mesma fotografia pode estar em test numa"
        " variante e em train em outra. Comparar variantes (E9) exige uma split única por"
        " fotografia.",
    ]
    return "\n\n".join(sections) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("measure")
    run.add_argument("dataset", type=Path)
    run.add_argument("manifest", type=Path)
    commands.add_parser("render").add_argument("profile", type=Path)
    args = parser.parse_args(argv)
    if args.command == "render":
        sys.stdout.write(render(json.loads(args.profile.read_text(encoding="utf-8"))))
        return 0
    if args.dataset.name != REVISION:
        parser.error(f"the dataset directory must be the pinned revision {REVISION}")
    print(json.dumps(measure(args.dataset, args.manifest, tf_decoder()), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
