import hashlib
import json
from pathlib import Path

import pytest

from deeplearning_redes_neurais.explore import (
    INDEX,
    PER_CLASS,
    SEED,
    ExploreError,
    build,
    check_copy,
    destination,
    main,
    select,
    verify,
)
from deeplearning_redes_neurais.splits import Row, read_csv, write_csv

ROOT = Path(__file__).parents[2]
CLASSES = ("Apple___healthy", "Grape___Esca")
SPLITS = ("train", "val", "test", "excluded")


def _rows(dataset: Path, per_split: int = 3) -> list[Row]:
    """Rows of every split; only train and val files exist, so reading another split fails."""
    rows = []
    for class_index, name in enumerate(CLASSES):
        for split in SPLITS:
            for i in range(per_split):
                path = f"raw/color/{name}/{split}-{i}.JPG"
                data = f"{name}/{split}/{i}".encode()
                if split in ("train", "val"):
                    (dataset / path).parent.mkdir(parents=True, exist_ok=True)
                    (dataset / path).write_bytes(data)
                digest = hashlib.sha256(data).hexdigest()
                rows.append(
                    Row(path, name, class_index, f"{name}:{split}{i}", "mapped", split, digest)
                )
    return rows


def test_select_keeps_only_train_and_val_up_to_per_class(tmp_path: Path) -> None:
    rows = _rows(tmp_path)
    chosen = select(rows, per_class=2)
    assert {row.split for row in chosen} == {"train", "val"}
    assert len(chosen) == 2 * len(CLASSES) * 2
    assert len(select(rows, per_class=10)) == 3 * len(CLASSES) * 2


def test_select_is_reproducible_and_depends_on_the_seed(tmp_path: Path) -> None:
    rows = _rows(tmp_path, per_split=20)
    assert select(rows, 5, seed=1) == select(list(reversed(rows)), 5, seed=1)
    assert select(rows, 5, seed=1) != select(rows, 5, seed=2)


def test_select_refuses_an_empty_sample() -> None:
    with pytest.raises(ExploreError, match="per_class"):
        select([], per_class=0)


def test_build_copies_only_train_and_val_with_their_index(tmp_path: Path) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "interim" / "explore"
    rows = select(_rows(dataset), per_class=3)

    assert build(rows, dataset, out) == len(rows)

    assert check_copy(out) == rows
    assert sorted(path.name for path in out.iterdir()) == [INDEX, "train", "val"]
    for row in rows:
        assert (out / str(destination(row))).read_bytes() == (dataset / row.path).read_bytes()
    assert not list(tmp_path.joinpath("interim").glob(".staging-*"))


@pytest.mark.parametrize("split", ["test", "excluded"])
def test_build_refuses_other_splits_before_reading_anything(tmp_path: Path, split: str) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    rows = _rows(dataset)
    wanted = [row for row in rows if row.split == "train"][:1]
    other = [row for row in rows if row.split == split][:1]
    with pytest.raises(ExploreError, match=f"split {split}"):
        build(wanted + other, dataset, out)
    assert not out.exists()
    assert not list(tmp_path.glob(".staging-*"))


@pytest.mark.parametrize(
    "path",
    [
        "raw/grayscale/Apple___healthy/train-0.JPG",
        "raw/segmented/Apple___healthy/train-0.JPG",
        "raw/color/Grape___Esca/train-0.JPG",
        "raw/color/Apple___healthy/../Apple___healthy/train-0.JPG",
        "raw/color/Apple___healthy/nested/train-0.JPG",
        "/raw/color/Apple___healthy/train-0.JPG",
        "raw/color/../train-0.JPG",
    ],
)
def test_only_color_images_of_their_own_class_are_copied(path: str) -> None:
    name = ".." if path.startswith("raw/color/../") else "Apple___healthy"
    row = Row(path, name, 0, "leaf", "mapped", "train", "0" * 64)
    with pytest.raises(ExploreError, match="not a color image"):
        destination(row)


def test_build_refuses_a_changed_image_and_leaves_nothing(tmp_path: Path) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    rows = select(_rows(dataset), per_class=1)
    (dataset / rows[-1].path).write_bytes(b"changed")
    with pytest.raises(ExploreError, match="sha256"):
        build(rows, dataset, out)
    assert not out.exists()
    assert not list(tmp_path.glob(".staging-*"))


def test_build_never_replaces_a_copy(tmp_path: Path) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    rows = select(_rows(dataset), per_class=1)
    build(rows, dataset, out)
    before = sorted(out.rglob("*"))
    with pytest.raises(ExploreError, match="already exists"):
        build(rows, dataset, out)
    assert sorted(out.rglob("*")) == before


@pytest.mark.parametrize(
    "extra",
    [
        "test/Apple___healthy/test-0.JPG",
        "train/Apple___healthy/x.JPG",
        f"test/Apple___healthy/{INDEX}",
        f"train/{INDEX}",
    ],
)
def test_check_copy_refuses_files_outside_the_index(tmp_path: Path, extra: str) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    build(select(_rows(dataset), per_class=1), dataset, out)
    (out / extra).parent.mkdir(parents=True, exist_ok=True)
    (out / extra).write_bytes(b"x")
    with pytest.raises(ExploreError, match="differs from its index"):
        check_copy(out)


def test_check_copy_refuses_a_test_row_in_the_index(tmp_path: Path) -> None:
    out = tmp_path / "explore"
    out.mkdir()
    row = Row(
        "raw/color/Apple___healthy/t.JPG", "Apple___healthy", 0, "l", "mapped", "test", "0" * 64
    )
    with (out / INDEX).open("w", encoding="utf-8", newline="") as stream:
        write_csv([row], stream)
    with pytest.raises(ExploreError, match="split test"):
        check_copy(out)


def test_main_builds_from_a_verified_split(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    split = tmp_path / "split.csv"
    rows = _rows(dataset)
    with split.open("w", encoding="utf-8", newline="") as stream:
        write_csv(rows, stream)
    digest = hashlib.sha256(split.read_bytes()).hexdigest()
    split.with_name("split.csv.sha256").write_text(f"{digest}  split.csv\n", encoding="utf-8")

    assert main(["build", str(split), str(dataset), str(out), "--per-class", "2"]) == 0
    assert capsys.readouterr().out == f"8 images in {out}\n"
    assert {row.split for row in check_copy(out)} == {"train", "val"}

    assert main(["build", str(split), str(dataset), str(out)]) == 1
    assert "already exists" in capsys.readouterr().err
    with split.open("a", encoding="utf-8") as stream:
        stream.write("\n")
    assert main(["build", str(split), str(dataset), str(tmp_path / "other")]) == 1
    assert "recorded sha256" in capsys.readouterr().err


NOTEBOOKS = sorted((ROOT / "notebooks").glob("*.ipynb"))


def test_there_is_an_exploration_notebook() -> None:
    assert ROOT / "notebooks" / "explore.ipynb" in NOTEBOOKS


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda path: path.name)
def test_notebooks_are_versioned_without_outputs(path: Path) -> None:
    notebook = json.loads(path.read_text("utf-8"))
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == []
            assert cell["execution_count"] is None


def _built(tmp_path: Path) -> tuple[list[Row], Path]:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    rows = _rows(dataset)
    build(select(rows, per_class=2), dataset, out)
    return rows, out


def test_verify_accepts_a_copy_of_the_versioned_split(tmp_path: Path) -> None:
    rows, out = _built(tmp_path)
    assert verify(rows, out) == check_copy(out)


def _rewrite_index(out: Path, change: dict[str, str]) -> None:
    rows = read_csv(out / INDEX)
    rows[0] = rows[0]._replace(**change)
    with (out / INDEX).open("w", encoding="utf-8", newline="") as stream:
        write_csv(rows, stream)


def test_verify_refuses_a_test_image_renamed_into_train(tmp_path: Path) -> None:
    rows, out = _built(tmp_path)
    test_row = next(row for row in rows if row.split == "test")
    first = check_copy(out)[0]
    data = b"pixels of a test image"
    (out / str(destination(first))).write_bytes(data)
    _rewrite_index(out, {"sha256": test_row.sha256})
    with pytest.raises(ExploreError, match="differs from the versioned split"):
        verify(rows, out)


@pytest.mark.parametrize(
    "change", [{"leaf_id": "other"}, {"label": "1"}, {"split": "val"}, {"sha256": "f" * 64}]
)
def test_verify_refuses_an_index_that_differs_from_the_split(
    tmp_path: Path, change: dict[str, str]
) -> None:
    rows, out = _built(tmp_path)
    if change.get("split") == "val":
        moved = check_copy(out)[0]
        target = out / "val" / moved.class_name / Path(moved.path).name
        (out / str(destination(moved))).rename(target)
    _rewrite_index(out, change)
    with pytest.raises(ExploreError, match="differs from the versioned split"):
        verify(rows, out)


def test_verify_refuses_a_changed_image(tmp_path: Path) -> None:
    rows, out = _built(tmp_path)
    (out / str(destination(check_copy(out)[0]))).write_bytes(b"changed")
    with pytest.raises(ExploreError, match="sha256"):
        verify(rows, out)


def test_main_verify(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    split = tmp_path / "split.csv"
    with split.open("w", encoding="utf-8", newline="") as stream:
        write_csv(_rows(dataset), stream)
    digest = hashlib.sha256(split.read_bytes()).hexdigest()
    split.with_name("split.csv.sha256").write_text(f"{digest}  split.csv\n", encoding="utf-8")
    assert main(["build", str(split), str(dataset), str(out), "--per-class", "1"]) == 0
    capsys.readouterr()
    assert main(["verify", str(split), str(out)]) == 0
    assert capsys.readouterr().out == f"4 images in {out}\n"
    (out / str(destination(check_copy(out)[0]))).write_bytes(b"changed")
    assert main(["verify", str(split), str(out)]) == 1
    assert "sha256" in capsys.readouterr().err


@pytest.mark.parametrize("entry", ["file", "folder", "link", "broken link"])
def test_verify_refuses_anything_outside_the_index(tmp_path: Path, entry: str) -> None:
    rows, out = _built(tmp_path)
    image = out / str(destination(check_copy(out)[0]))
    target = out / "test" / "Apple___healthy" / INDEX
    target.parent.mkdir(parents=True)
    if entry == "file":
        target.write_bytes(b"pixels of a test image")
    elif entry == "folder":
        target.mkdir()
    elif entry == "link":
        target.symlink_to(image)
    else:
        target.symlink_to(tmp_path / "missing")
    with pytest.raises(ExploreError, match=r"differs from its index|not a regular file"):
        verify(rows, out)


def test_a_link_in_place_of_an_image_is_refused(tmp_path: Path) -> None:
    rows, out = _built(tmp_path)
    first, second = check_copy(out)[:2]
    image = out / str(destination(first))
    image.unlink()
    image.symlink_to(out / str(destination(second)))
    with pytest.raises(ExploreError, match="not a regular file"):
        verify(rows, out)


def test_an_empty_extra_folder_is_refused(tmp_path: Path) -> None:
    _, out = _built(tmp_path)
    (out / "test").mkdir()
    with pytest.raises(ExploreError, match="differs from its index"):
        check_copy(out)


def test_a_missing_image_is_refused(tmp_path: Path) -> None:
    _, out = _built(tmp_path)
    (out / str(destination(check_copy(out)[0]))).unlink()
    with pytest.raises(ExploreError, match="differs from its index"):
        check_copy(out)


def test_build_publishes_the_copy_only_when_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import deeplearning_redes_neurais.explore as explore

    dataset, out = tmp_path / "dataset", tmp_path / "explore"
    rows = select(_rows(dataset), per_class=1)
    seen: list[bool] = []
    publish = explore.publish_new_file

    def spy(path: Path, contents: bytes) -> None:
        seen.append(out.exists())
        publish(path, contents)

    monkeypatch.setattr(explore, "publish_new_file", spy)
    build(rows, dataset, out)
    assert seen == [False] * len(rows)
    assert check_copy(out) == rows


def test_selection_is_ordered_by_split_class_and_path(tmp_path: Path) -> None:
    rows = _rows(tmp_path, per_split=5)
    chosen = select(list(reversed(rows)), per_class=3)
    assert chosen == sorted(chosen, key=lambda row: (row.split, row.class_name, row.path))


def test_defaults_give_sixteen_images_per_class_and_split() -> None:
    assert (PER_CLASS, SEED) == (16, 42)
    rows = [
        Row(f"raw/color/A/{split}-{i:02}.JPG", "A", 0, f"l{i}", "mapped", split, "0" * 64)
        for split in ("train", "val")
        for i in range(40)
    ]
    assert select(rows) == select(rows, 16, 42)
    assert len(select(rows)) == 32


def test_a_linked_index_is_refused(tmp_path: Path) -> None:
    rows, out = _built(tmp_path)
    moved = tmp_path / "index.csv"
    (out / INDEX).rename(moved)
    (out / INDEX).symlink_to(moved)
    with pytest.raises(ExploreError, match="not a regular file"):
        verify(rows, out)
