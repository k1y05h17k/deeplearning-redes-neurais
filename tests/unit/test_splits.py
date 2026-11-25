import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from deeplearning_redes_neurais import splits
from deeplearning_redes_neurais.splits import (
    EXCLUDED,
    TARGET_SPOT,
    TEST,
    TRAIN,
    VAL,
    Row,
    SplitError,
    check,
    read_csv,
    render,
    resolve_leaf,
    write_csv,
)

# Changing the split changes every later result: it must be a reviewed decision (ADR-0005).
SPLIT_SHA256 = "856626bf09a4617baa9af14f1d596faa4db8edc4beabfeb31891688c0e016574"
MANIFEST_SHA256 = "5040093972c0b7ba4ff583cd134941b4c9007f043b7ac721873ac2ff6b9c1b0b"
GENERATED_WITH = {"scikit-learn": "1.9.1", "numpy": "2.5.5"}
REPORTS = Path(__file__).parents[2] / "reports" / "data"
LEAF_MAP = {"com.g_fl 0007": [f"{TARGET_SPOT}:::9.0"]}


def _row(path: str, split: str, leaf: str = "", sha: str = "", label: int = 0) -> Row:
    return Row(path, "AB"[label], label, leaf or path, "mapped", split, sha or path)


@pytest.mark.parametrize(
    ("path", "leaf_map", "expected"),
    [
        (
            f"raw/color/{TARGET_SPOT}/u___Com.G_TgS_FL 0007.JPG",
            LEAF_MAP,
            (f"{TARGET_SPOT}:::9.0", "recovered"),
        ),
        (
            f"raw/color/{TARGET_SPOT}/u___Com.G_TgS_FL 0008.JPG",
            LEAF_MAP,
            ("fallback_Com.G_TgS_FL 0008", "fallback"),
        ),
        (  # the inference is limited to Target_Spot
            "raw/color/Other/u___Com.G_TgS_FL 0007.JPG",
            LEAF_MAP,
            ("fallback_Com.G_TgS_FL 0007", "fallback"),
        ),
        (  # ambiguous or foreign suggestions are not accepted
            f"raw/color/{TARGET_SPOT}/u___Com.G_TgS_FL 0007.JPG",
            {"com.g_fl 0007": [f"{TARGET_SPOT}:::9.0", f"{TARGET_SPOT}:::8.0"]},
            ("fallback_Com.G_TgS_FL 0007", "fallback"),
        ),
        (
            f"raw/color/{TARGET_SPOT}/u___Com.G_TgS_FL 0007.JPG",
            {"com.g_fl 0007": ["Other:::9.0"]},
            ("fallback_Com.G_TgS_FL 0007", "fallback"),
        ),
        ("raw/color/A/u___X 1.JPG", {"x 1": ["A:::1.0"]}, ("A:::1.0", "mapped")),
        ("raw/color/A/u___GHLB2 Leaf 113.4.JPG", {}, ("named_A/ghlb2 leaf 113", "named")),
        ("raw/color/A/u___GHLB Leaf 2 Day 16.JPG", {}, ("named_A/ghlb leaf 2", "named")),
        ("raw/color/A/u___GHLB_PS  leaf 12.1 day 3.JPG", {}, ("named_A/ghlb_ps leaf 12", "named")),
        ("raw/color/A/u___GHLB Leaf 21.JPG", {}, ("named_A/ghlb leaf 21", "named")),
        ("raw/color/A/u___X Leaf 3.JPG", {"x leaf 3": ["A:::1.0"]}, ("A:::1.0", "mapped")),
        ("raw/color/A/u___Leafy 3.JPG", {}, ("fallback_Leafy 3", "fallback")),
    ],
)
def test_resolve_leaf(path: str, leaf_map: dict[str, list[str]], expected: tuple[str, str]) -> None:
    assert resolve_leaf(path, leaf_map) == expected


def _dataset(tmp_path: Path) -> tuple[Path, Path]:
    dataset = tmp_path / "plantvillage" / splits.REVISION
    lists: dict[str, list[str]] = {"train": [], "test": []}
    hashes = {}
    leaf_map = {}
    for name in ("A", "B"):
        for number in range(200):  # 100 leaves with two photographs each
            path = f"raw/color/{name}/u{number}___{name} {number}.JPG"
            leaf_map[f"{name.lower()} {number}"] = [f"{name}:::{number // 2}.0"]
            lists["test" if number >= 180 else "train"].append(path)
            hashes[path] = f"{name}{number}"
    extra = {
        "raw/color/A/u___Z 1.JPG": ("train", "z1"),  # same fallback id as a test image
        "raw/color/A/v___Z 1 copy.JPG": ("test", "z1copy"),
        "raw/color/B/u___Z 2.JPG": ("train", "A190"),  # same bytes as a test image
        "raw/color/B/u___A 199.JPG": ("train", "moved"),  # same mapped leaf as a test image
        "raw/color/A/u___G Leaf 5.1.JPG": ("train", "leaf5.1"),  # same named leaf as a test image
        "raw/color/A/u___G Leaf 5 Day 2.JPG": ("test", "leaf5"),
        "raw/color/B/u___G Leaf 5.2.JPG": ("train", "leaf5.2"),  # other class: another leaf
        "raw/color/B/u___A 10.JPG": ("train", "A10 in B"),
    }
    for path, (split, digest) in extra.items():
        lists[split].append(path)
        hashes[path] = digest
    (dataset / "splits").mkdir(parents=True)
    for split, paths in lists.items():
        (dataset / "splits" / f"color_{split}.txt").write_text("\n".join(paths))
    (dataset / "leaf_grouping").mkdir()
    (dataset / "leaf_grouping" / "leaf-map.json").write_text(json.dumps(leaf_map))
    prefix = f"plantvillage/{splits.REVISION}"
    files = [{"path": f"{prefix}/{p}", "sha256": h} for p, h in hashes.items()]
    files.append({"path": f"{prefix}/raw/grayscale/A/1.JPG", "sha256": "other variant"})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"files": files}))
    return dataset, manifest


def test_build_excludes_train_images_related_to_test_and_keeps_test(tmp_path: Path) -> None:
    dataset, manifest = _dataset(tmp_path)

    rows = splits.build(dataset, manifest)

    by_split: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        by_split[row.split].add(row.path)
    assert by_split[EXCLUDED] == {
        "raw/color/A/u___Z 1.JPG",
        "raw/color/B/u___Z 2.JPG",
        "raw/color/B/u___A 199.JPG",
        "raw/color/A/u___G Leaf 5.1.JPG",
    }
    listed = (dataset / "splits" / "color_test.txt").read_text().splitlines()
    assert by_split[TEST] == set(listed)
    assert {r.class_name: r.label for r in rows} == {"A": 0, "B": 1}
    assert [r.path for r in rows] == sorted(r.path for r in rows)

    kept = len(by_split[TRAIN]) + len(by_split[VAL])
    assert kept == 362
    assert 0.12 <= len(by_split[VAL]) / kept <= 0.18


def test_validation_is_stratified_by_class() -> None:
    labels = [number % 20 for number in range(400)]  # 20 classes with 20 single-image leaves

    chosen = splits.validation_indices(labels, [str(number) for number in range(400)])

    assert Counter(labels[index] for index in chosen) == dict.fromkeys(range(20), 3)


def test_build_is_deterministic(tmp_path: Path) -> None:
    dataset, manifest = _dataset(tmp_path)
    outputs = []
    for _ in range(2):
        stream = io.StringIO()
        write_csv(splits.build(dataset, manifest), stream)
        outputs.append(stream.getvalue())
        assert "\r" not in outputs[-1]
        train = dataset / "splits" / "color_train.txt"  # the listing order must not matter
        train.write_text("\n".join(reversed(train.read_text().splitlines())))

    assert outputs[0] == outputs[1]


@pytest.mark.parametrize("change", ["unlisted", "missing", "repeated"])
def test_build_requires_lists_and_manifest_to_agree(tmp_path: Path, change: str) -> None:
    dataset, manifest = _dataset(tmp_path)
    train = dataset / "splits" / "color_train.txt"
    lines = train.read_text().splitlines()
    if change == "unlisted":
        lines = lines[1:]
    elif change == "missing":
        lines.append("raw/color/A/absent.JPG")
    else:
        lines.append(lines[0])
    train.write_text("\n".join(lines))

    with pytest.raises(SplitError, match="do not cover"):
        splits.build(dataset, manifest)


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([_row("a", TRAIN, "L"), _row("b", VAL, "L")], "leaf_id"),
        ([_row("a", TRAIN, "L"), _row("b", TEST, "L")], "leaf_id"),
        ([_row("a", VAL, "L"), _row("b", TEST, "L")], "leaf_id"),
        ([_row("a", TRAIN, sha="s"), _row("b", TEST, sha="s")], "sha256"),
        ([_row("a", TRAIN), _row("a", TRAIN)], "repeated"),
        ([_row("a", "dev")], "unknown split"),
        ([_row("a", TRAIN, label=1)], "labels"),
        ([_row("a", TRAIN), _row("b", TRAIN)._replace(label=1)], "labels"),
    ],
)
def test_check_rejects_broken_splits(rows: list[Row], message: str) -> None:
    with pytest.raises(SplitError, match=message):
        check(rows)


def test_build_and_render_check_their_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dataset, manifest = _dataset(tmp_path)
    content = json.loads(manifest.read_text())
    for entry in content["files"]:  # two leaves with the same bytes, one in val, one in train
        if entry["path"].endswith(("A 0.JPG", "A 100.JPG")):
            entry["sha256"] = "same"
    manifest.write_text(json.dumps(content))

    def first_leaf(labels: list[int], groups: list[str]) -> set[int]:
        return {index for index, group in enumerate(groups) if group == "A:::0.0"}

    monkeypatch.setattr(splits, "validation_indices", first_leaf)

    with pytest.raises(SplitError, match="sha256"):
        splits.build(dataset, manifest)
    with pytest.raises(SplitError, match="leaf_id"):
        render([_row("a", TRAIN, "L"), _row("b", VAL, "L")], "digest", "manifest-digest")


def test_build_stratifies_the_kept_train_images_by_class_and_leaf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dataset, manifest = _dataset(tmp_path)
    seen: list[tuple[int, str]] = []

    def record(labels: list[int], groups: list[str]) -> set[int]:
        seen.extend(zip(labels, groups, strict=True))
        return set()

    monkeypatch.setattr(splits, "validation_indices", record)

    rows = splits.build(dataset, manifest)

    expected = [(row.label, row.leaf_id) for row in rows if row.split == TRAIN]
    assert Counter(seen) == Counter(expected)
    assert {label for label, _ in seen} == {0, 1}


def test_render_lists_named_leaves_repeated_between_classes_and_splits() -> None:
    def named(path: str, split: str, leaf: str, label: int = 0) -> Row:
        row = _row(f"raw/color/{'AB'[label]}/u___{path}.JPG", split, label=label)
        return row._replace(leaf_source="named", leaf_id=f"named_{'AB'[label]}/{leaf}")

    rows = [
        named("G Leaf 7.1", TRAIN, "g leaf 7"),
        named("G Leaf 7.2", TEST, "g leaf 7", 1),
        named("G Leaf 8.1", TRAIN, "g leaf 8"),  # same split: not a leak
        named("G Leaf 8.2", TRAIN, "g leaf 8", 1),
        named("G Leaf 9.1", EXCLUDED, "g leaf 9"),  # not used
        named("G Leaf 9.2", TEST, "g leaf 9", 1),
        _row("raw/color/A/u___X.JPG", VAL)._replace(leaf_id="A/g leaf 8"),  # not named
    ]

    assert splits.repeated_names(rows) == [rows[:2]]
    text = render(rows, "digest", "manifest-digest")
    assert "em splits diferentes: 1." in text
    assert "vazamento possível conhecido" in text
    assert "| `g leaf 7` | `G Leaf 7.1` | `A` | train |" in text
    assert "| `g leaf 7` | `G Leaf 7.2` | `B` | test |" in text
    assert "g leaf 8" not in text and "g leaf 9" not in text

    assert "em splits diferentes: 0." in render(rows[2:], "digest", "manifest-digest")


def test_check_ignores_excluded_rows_when_intersecting() -> None:
    check([_row("a", EXCLUDED, "L", "s"), _row("b", TEST, "L", "s"), _row("c", TRAIN, "M", "t")])


def test_csv_round_trip_and_header(tmp_path: Path) -> None:
    rows = [_row('a, "quoted"', TRAIN), _row("b", TEST)]
    path = tmp_path / "split.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        write_csv(rows, stream)

    assert read_csv(path) == rows
    path.write_text("path,split\n")
    with pytest.raises(SplitError, match="header"):
        read_csv(path)


def test_render_counts_fallback_and_never_claims_absence_of_leakage() -> None:
    rows = [
        _row("a", TRAIN)._replace(leaf_source="fallback"),
        _row("b", VAL),
        _row("c", TEST, "L", "s")._replace(leaf_source="fallback"),
        _row("d", EXCLUDED, "L", "s")._replace(leaf_source="fallback"),
        _row("e", EXCLUDED, "L", "t")._replace(leaf_source="recovered"),
    ]

    text = render(rows, "digest", "manifest-digest")

    assert "| sha256 do manifesto local | `manifest-digest` |" in text
    assert "`mohanty/PlantVillage`" in text and "CC BY-SA 3.0" in text
    assert "1 em train, 0 em val, 1 em test" in text
    assert "não prova ausência de vazamento" in text
    assert "2 imagens do train da fonte" in text
    assert "Entre elas, 1 têm o mesmo" in text
    assert "| 0 | A | 1 | 1 | 1 | 2 | 50.0% |" in text
    assert "| excluded | 2 | 1 | 0 | 1 | 0 | 1 |" in text
    assert "Validação: 50.0% das 2 imagens" in text


def test_render_counts_each_origin_of_the_exclusions() -> None:
    sources = ["fallback", *["recovered"] * 2, *["named"] * 3, *["mapped"] * 4]
    rows = [_row("t", TEST, "L")]
    for number, source in enumerate(sources):
        rows.append(_row(f"e{number}", EXCLUDED, "L")._replace(leaf_source=source))

    text = render(rows, "digest", "manifest-digest")

    assert "10 imagens do train da fonte" in text
    assert "imagem do test: 1 `fallback`" in text
    assert "2 com folha recuperada" in text
    assert "3 com folha pelo nome" in text
    assert "4 com folha mapeada" in text


def test_main_builds_the_csv_and_reports_on_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dataset, manifest = _dataset(tmp_path)

    assert splits.main(["build", str(dataset), str(manifest)]) == 0
    split = tmp_path / "split.csv"
    split.write_text(capsys.readouterr().out, encoding="utf-8", newline="")
    assert read_csv(split) == splits.build(dataset, manifest)

    assert splits.main(["report", str(split), str(manifest)]) == 0
    text = capsys.readouterr().out
    digest = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (split, manifest)}
    assert f"| sha256 do manifesto local | `{digest[manifest]}` |" in text
    assert f"| sha256 de `split-color.csv` | `{digest[split]}` |" in text


def test_versioned_split_is_intact(monkeypatch: pytest.MonkeyPatch) -> None:
    path = REPORTS / "split-color.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == SPLIT_SHA256
    assert (REPORTS / "split-color.csv.sha256").read_text().split() == [digest, path.name]

    rows = read_csv(path)
    check(rows)
    # The report holds the hashes of the code: changing it requires `make data-split` again.
    monkeypatch.setattr(splits, "version", GENERATED_WITH.__getitem__)
    report = (REPORTS / "split-color.md").read_text(encoding="utf-8")
    assert render(rows, digest, MANIFEST_SHA256) == report

    assert Counter(row.split for row in rows) == {
        TRAIN: 36146,
        VAL: 6382,
        TEST: 10709,
        EXCLUDED: 1068,
    }
    assert {row.class_name for row in rows if row.split == VAL} == {r.class_name for r in rows}
    assert len({row.class_name for row in rows}) == 38
    known = splits.repeated_names(rows)  # declared limitation, decided by the user (ADR-0005)
    assert [sorted((r.class_name, r.split) for r in group) for group in known] == [
        [("Tomato___Late_blight", TRAIN), ("Tomato___healthy", VAL)],
        [("Tomato___Late_blight", TRAIN), ("Tomato___healthy", TEST)],
    ]


def test_main_requires_the_pinned_revision(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        splits.main(["build", str(tmp_path), str(tmp_path / "m.json")])
