import json
import struct
from pathlib import Path

import pytest

from deeplearning_redes_neurais import profiling
from deeplearning_redes_neurais.leaf_ids import image_identifier, is_fallback, leaf_id
from deeplearning_redes_neurais.profiling import read_header, render


def _jpeg(width: int = 256, height: int = 256, channels: int = 3, tag: bytes = b"") -> bytes:
    app0 = b"\xff\xe0" + struct.pack(">H", 2 + len(tag)) + tag
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 8 + 3 * channels, 8, height, width, channels)
    return b"\xff\xd8" + app0 + b"\xff" + sof + bytes(3 * channels) + b"\xff\xda"


def _png(color_type: int = 6, width: int = 10, height: int = 20) -> bytes:
    ihdr = struct.pack(">IIBB", width, height, 8, color_type)
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + ihdr


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("uuid___RS_HL 0105.JPG", "RS_HL 0105"),
        ("uuid___Mary_HL 9211_final_masked.jpg", "Mary_HL 9211"),
        ("RS_Rust 1563.JPG", "RS_Rust 1563"),
        ("uuid___FREC_Pwd.M 0253 copy 2.jpg", "FREC_Pwd.M 0253"),
        ("uuid___X 1.png", "X 1"),
        ("uuid___X 1.jpeg", "X 1.jpeg"),  # the source does not strip this suffix
    ],
)
def test_image_identifier_follows_the_source(name: str, expected: str) -> None:
    assert image_identifier(name) == expected


def test_leaf_id_rules() -> None:
    leaf_map = {
        "one": ["Other___class:::1.0"],
        "two": ["Soybean___healthy:::398.0", "Apple___healthy:::101.0"],
    }

    assert leaf_id("u___One.JPG", "A", leaf_map) == "Other___class:::1.0"  # class not checked
    assert leaf_id("u___Two.JPG", "Apple___healthy", leaf_map) == "Apple___healthy:::101.0"
    assert leaf_id("u___Two.JPG", "Corn", leaf_map) == "fallback_Two"
    assert leaf_id("u___Absent 3.JPG", "A", leaf_map) == "fallback_Absent 3"
    assert is_fallback("fallback_Two") and not is_fallback("A:::1.0")


def test_read_header() -> None:
    assert read_header(_jpeg(300, 200, 1)) == ("jpeg", 300, 200, 1)
    assert read_header(_jpeg(tag=b"\xff\xc0 not a frame")) == ("jpeg", 256, 256, 3)
    assert read_header(_png()) == ("png", 10, 20, 4)


@pytest.mark.parametrize(
    "data", [b"", b"GIF89a", b"\xff\xd8", _jpeg()[:6], b"\xff\xd8\xff\xe0\x00\x00" * 3]
)
def test_read_header_rejects_bad_data(data: bytes) -> None:
    with pytest.raises(ValueError, match="JPEG"):
        read_header(data)


def _dataset(tmp_path: Path) -> tuple[Path, Path]:
    dataset = tmp_path / "plantvillage" / "rev"
    content = {
        "A/u1___L 1.JPG": ("train", b"same"),
        "A/u2___L 2.JPG": ("test", b"same"),  # exact duplicate across splits
        "A/u3___L 3.JPG": ("train", b"3"),
        "A/L 4.JPG": ("test", b"4"),  # renamed in segmented
        "B/u5___L 5.JPG": ("test", b"5"),
        "B/u6___L 5.JPG": ("train", b"6"),  # same fallback group, other split
    }
    moved = {"A/u1___L 1.JPG": "test", "A/u2___L 2.JPG": "train", "A/L 4.JPG": "train"}
    files = []
    for variant in profiling.VARIANTS:
        lists: dict[str, list[str]] = {"train": [], "test": []}
        for name, (split, tag) in content.items():
            if variant != "color":
                split = moved.get(name, split)
            if variant == "segmented":
                name = name.replace("/L 4", "/u4___L 4").replace(".JPG", "_final_masked.jpg")
            path = f"raw/{variant}/{name}"
            target = dataset / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(_jpeg(tag=variant.encode() + tag))
            lists[split].append(path)
            files.append({"path": f"plantvillage/rev/{path}", "sha256": f"{variant}{tag!r}"})
        lists["train"].append(f"raw/{variant}/A/missing.JPG")
        extra = f"raw/{variant}/A/unlisted.JPG"
        (dataset / extra).write_bytes(b"broken")
        files.append({"path": f"plantvillage/rev/{extra}", "sha256": f"{variant}extra"})
        (dataset / "splits").mkdir(exist_ok=True)
        for split, paths in lists.items():
            (dataset / "splits" / f"{variant}_{split}.txt").write_text("\n".join(paths) + "\n")
    (dataset / "leaf_grouping").mkdir()
    leaf_map = {
        "l 1": ["A:::1.0"],
        "l 2": ["A:::1.0"],
        "l 3": ["Old name:::9.0"],
        "x 5": ["B:::2.0"],
        "y 6": ["B:::3.0", "C:::4.0"],
    }
    (dataset / "leaf_grouping" / "leaf-map.json").write_text(json.dumps(leaf_map))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"files": files}))
    return dataset, manifest


def test_measure_reports_the_planted_problems(tmp_path: Path) -> None:
    dataset, manifest = _dataset(tmp_path)

    profile = profiling.measure(dataset, manifest, lambda data: b"3" not in data)

    color = profile["variants"]["color"]
    assert color["files"] == 7
    assert color["images_per_split"] == {"train": 3, "test": 3}
    assert color["images_per_class"]["B"] == {"total": 2, "train": 1, "test": 1}
    assert color["listed_but_missing"] == ["raw/color/A/missing.JPG"]
    assert color["present_but_unlisted"] == ["raw/color/A/unlisted.JPG"]
    assert color["unreadable_headers"] == ["raw/color/A/unlisted.JPG"]
    assert color["undecodable_train_images"] == ["raw/color/A/u3___L 3.JPG"]
    assert color["imbalance"] == {"largest": ["A", 5], "smallest": ["B", 2], "ratio": 2.5}
    assert color["duplicates"]["groups_across_splits"] == [
        ["raw/color/A/u1___L 1.JPG", "raw/color/A/u2___L 2.JPG"]
    ]
    leaves = color["leaves"]
    assert leaves["coverage"] == {
        "train": {"fallback": 1, "mapped": 2},
        "test": {"fallback": 2, "mapped": 1},
    }
    assert leaves["mapped_leaves_in_train_and_test"]["group_ids"] == ["A:::1.0"]
    assert leaves["fallback_groups_in_train_and_test"]["group_ids"] == ["fallback_L 5"]
    assert leaves["mapped_images_whose_leaf_names_another_class"] == 1
    assert leaves["mapped_leaves"] == 2
    assert leaves["images_per_mapped_leaf"] == {"1": 1, "2": 1}
    assert leaves["mapped_leaves_with_several_classes"] == 0
    assert leaves["fallback_groups"] == 2
    assert leaves["fallback_groups_with_several_images"] == 1
    assert profile["across_variants"]["grayscale"]["split_pairs"] == {
        "color test / grayscale test": 1,
        "color test / grayscale train": 2,
        "color train / grayscale test": 1,
        "color train / grayscale train": 2,
    }
    assert profile["across_variants"]["segmented"]["only_in_color"] == ["A/L 4"]
    assert profile["across_variants"]["segmented"]["identifier_count_differences"] == {}
    assert color["not_256x256_rgb_jpeg"] == []
    assert profile["leaf_map"]["keys_no_color_image_uses"] == {"B": 2, "C": 1}
    assert profile["leaf_map"]["keys_with_several_suggestions"] == 1

    text = render(profile)
    assert "| B | 2 | 1 | 1 | 0.0% |" in text
    assert "não se afirma ausência de vazamento" in text
    assert "(1 do test de `grayscale`, 1 do test de `segmented`, casadas" in text


def test_test_photographs_are_never_decoded(tmp_path: Path) -> None:
    dataset, manifest = _dataset(tmp_path)
    decoded: list[bytes] = []

    def decodes(data: bytes) -> bool:
        decoded.append(data)
        return True

    profiling.measure(dataset, manifest, decodes)

    for tag in (b"4", b"5"):  # color test, including the photo renamed in segmented
        assert not any(variant + tag in d for d in decoded for variant in (b"color", b"grayscale"))
        assert not any(b"segmented" + tag in d for d in decoded)
    assert not any(b"same" in d for d in decoded)  # its content is in the test split (L 2)
    assert sorted(d[6:20].split(b"\xff")[0] for d in decoded if b"color" in d) == [
        b"color3",
        b"color6",
    ]


def test_train_copies_of_a_color_test_photograph_are_not_decoded(tmp_path: Path) -> None:
    dataset = tmp_path / "rev"
    (dataset / "splits").mkdir(parents=True)
    paths = [f"raw/segmented/A/u{n}___L {n}_final_masked.jpg" for n in (1, 2, 3)]
    for path in paths:
        (dataset / path).parent.mkdir(parents=True, exist_ok=True)
        (dataset / path).write_bytes(_jpeg(tag=path.encode()))
    (dataset / "splits" / "segmented_train.txt").write_text("\n".join(paths))
    (dataset / "splits" / "segmented_test.txt").write_text("")
    hashes = dict(zip(paths, ("copy", "copy", "other"), strict=True))
    decoded: list[bytes] = []

    def decodes(data: bytes) -> bool:
        decoded.append(data)
        return True

    # L 1 is in the color test split; L 2 has the same bytes under another identifier.
    profiling.profile_variant(dataset, "segmented", hashes, {}, frozenset({"A/l 1"}), decodes)

    assert len(decoded) == 1
    assert b"L 3" in decoded[0]


def test_measure_reports_format_and_duplicate_problems(tmp_path: Path) -> None:
    content = {
        "A/u1___L 1.JPG": ("train", _jpeg(), "dup-train"),
        "A/u2___L 2.JPG": ("train", _jpeg(), "dup-train"),
        "A/u3___L 3.JPG": ("train", _jpeg(), "dup-train"),
        "A/u4___L 4.JPG": ("test", _jpeg(), "dup-test"),
        "B/u5___L 5.JPG": ("test", _jpeg(), "dup-test"),
        "B/u6___L 6.JPG": ("train", _png(2, 256, 256), "png-named-jpg"),
        "B/u7___L 7.png": ("train", _png(2, 256, 256), "png"),
        "B/u8___L 8.JPG": ("train", _jpeg(width=254), "width"),
        "B/u9___L 9.JPG": ("train", _jpeg(height=255), "height"),
        "B/u10___L 10.JPG": ("train", _jpeg(channels=1), "gray"),
        "B/u11___L 11.JPG": ("train", _jpeg(), "dup-train-2"),
        "B/u12___L 12.JPG": ("train", _jpeg(), "dup-train-2"),
    }
    dataset = tmp_path / "rev"
    (dataset / "splits").mkdir(parents=True)
    hashes = {}
    lists: dict[str, list[str]] = {"train": [], "test": []}
    for name, (split, data, digest) in content.items():
        path = f"raw/color/{name}"
        (dataset / path).parent.mkdir(parents=True, exist_ok=True)
        (dataset / path).write_bytes(data)
        hashes[path] = digest
        lists[split].append(path)
    lists["test"].append("raw/color/B/u9___L 9.JPG")  # listed in both splits
    for split, paths in lists.items():
        (dataset / "splits" / f"color_{split}.txt").write_text("\n".join(paths))

    report, _ = profiling.profile_variant(dataset, "color", hashes, {}, frozenset(), lambda _: True)

    assert report["listed_more_than_once"] == ["raw/color/B/u9___L 9.JPG"]
    assert report["formats"] == {"jpeg": 10, "png": 2}
    assert report["extensions"] == {".JPG": 11, ".png": 1}
    assert report["dimensions"] == {"256x256": 10, "254x256": 1, "256x255": 1}
    assert report["channels"] == {"3": 11, "1": 1}
    assert report["decoded_train_images"] == 9
    assert report["extension_differs_from_format"] == ["raw/color/B/u6___L 6.JPG"]
    assert report["not_256x256_rgb_jpeg"] == [
        "raw/color/B/u10___L 10.JPG (jpeg, 256x256, 1 canais)",
        "raw/color/B/u6___L 6.JPG (png, 256x256, 3 canais)",
        "raw/color/B/u7___L 7.png (png, 256x256, 3 canais)",
        "raw/color/B/u8___L 8.JPG (jpeg, 254x256, 3 canais)",
        "raw/color/B/u9___L 9.JPG (jpeg, 256x255, 3 canais)",
    ]
    assert report["duplicates"] == {
        "groups": 3,
        "redundant_files": 4,
        "groups_across_splits": [],
        "groups_across_classes": [["raw/color/A/u4___L 4.JPG", "raw/color/B/u5___L 5.JPG"]],
        "groups_within_train": 2,
        "groups_within_test": 1,
    }


def test_main_requires_the_pinned_revision(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        profiling.main(["measure", str(tmp_path), str(tmp_path / "m.json")])
