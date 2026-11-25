import hashlib
import io
import stat
import sys
import types
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

from deeplearning_redes_neurais import ingest
from deeplearning_redes_neurais.ingest import IngestError, safe_extract, verify_stream


def _zip(path: Path, entries: list[tuple[str, bytes]]) -> Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name, data in entries:
            bundle.writestr(name, data)
    return path


def test_safe_extract_writes_regular_files(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "ok.zip", [("raw/color/A/1.JPG", b"x"), ("raw/color/B/2.JPG", b"yy")])
    out = tmp_path / "out"
    out.mkdir()

    assert safe_extract(archive, out) == 2
    assert (out / "raw/color/B/2.JPG").read_bytes() == b"yy"


@pytest.mark.parametrize(
    "name", ["../escape.txt", "/abs.txt", "raw/../../escape.txt", "raw\\win.txt"]
)
def test_safe_extract_rejects_unsafe_paths(tmp_path: Path, name: str) -> None:
    archive = _zip(tmp_path / "bad.zip", [("raw/ok.txt", b"ok"), (name, b"bad")])
    out = tmp_path / "out"
    out.mkdir()

    with pytest.raises(IngestError, match="Unsafe"):
        safe_extract(archive, out)
    assert not any(out.iterdir())  # validated before writing anything
    assert not (tmp_path / "escape.txt").exists()


def test_safe_extract_rejects_symlinks(tmp_path: Path) -> None:
    archive = tmp_path / "link.zip"
    info = zipfile.ZipInfo("raw/link")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(info, "/etc/passwd")

    with pytest.raises(IngestError, match="Symbolic link"):
        safe_extract(archive, tmp_path)


def test_safe_extract_rejects_duplicates(tmp_path: Path) -> None:
    archive = tmp_path / "dup.zip"
    with pytest.warns(UserWarning, match="Duplicate name"):
        _zip(archive, [("raw/a.txt", b"1"), ("RAW/A.txt", b"2"), ("raw/a.txt", b"3")])

    with pytest.raises(IngestError, match="Duplicate"):
        safe_extract(archive, tmp_path / "out")


def test_safe_extract_rejects_names_differing_only_in_case(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "case.zip", [("raw/a.txt", b"1"), ("RAW/A.TXT", b"2")])

    with pytest.raises(IngestError, match="Duplicate"):
        safe_extract(archive, tmp_path / "out")


def test_safe_extract_enforces_limits(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "big.zip", [("a", b"0" * 100), ("b", b"1" * 100)])

    with pytest.raises(IngestError, match="entries"):
        safe_extract(archive, tmp_path, max_members=1)
    with pytest.raises(IngestError, match="declares"):
        safe_extract(archive, tmp_path, max_bytes=150)


def test_safe_extract_counts_decompressed_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive = _zip(tmp_path / "bomb.zip", [("a", b"0" * 10)])
    monkeypatch.setattr(zipfile.ZipFile, "open", lambda *_: io.BytesIO(b"0" * 1000))

    with pytest.raises(IngestError, match="expands beyond"):
        safe_extract(archive, tmp_path / "out", max_bytes=100)


def test_safe_extract_never_writes_more_than_declared(tmp_path: Path) -> None:
    data = b"0" * 1000
    archive = tmp_path / "lying.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("a", data)
    raw = archive.read_bytes()
    real, fake = len(data).to_bytes(4, "little"), (10).to_bytes(4, "little")
    assert raw.count(real) == 2  # local header and central directory
    archive.write_bytes(raw.replace(real, fake))
    out = tmp_path / "out"

    with pytest.raises(zipfile.BadZipFile):
        safe_extract(archive, out, max_bytes=100)
    assert sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) <= 10


def test_verify_stream_checks_size_and_hash_and_rewinds() -> None:
    stream = io.BytesIO(b"content")
    digest = hashlib.sha256(b"content").hexdigest()

    verify_stream(stream, "f", size=7, sha256=digest)
    assert stream.tell() == 0
    with pytest.raises(IngestError, match="size"):
        verify_stream(stream, "f", size=8, sha256=digest)
    with pytest.raises(IngestError, match="sha256"):
        verify_stream(stream, "f", size=7, sha256="0" * 64)


def test_hub_download_pins_revision_and_sends_no_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}

    def fake(repo_id: str, filename: str, **kwargs: object) -> str:
        seen.update(kwargs, repo_id=repo_id, filename=filename)
        return str(tmp_path / filename)

    module = types.ModuleType("huggingface_hub")
    module.__dict__["hf_hub_download"] = fake
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)

    assert ingest.hub_download("README.md", tmp_path) == tmp_path / "README.md"
    assert seen == {
        "repo_id": "mohanty/PlantVillage",
        "filename": "README.md",
        "repo_type": "dataset",
        "revision": "9e97599868962bd0079b8db4b7f1efa9185fa1e7",
        "local_dir": tmp_path,
        "token": False,
    }


Downloader = Callable[[str, Path], Path]


def _fake_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, tamper: bool = False
) -> tuple[Downloader, list[str]]:
    source = tmp_path / "source"
    source.mkdir()
    archive = _zip(
        source / "data.zip",
        [("raw/color/A/1.JPG", b"img1"), ("raw/segmented/A/1_final_masked.jpg", b"img2")],
    )
    data = archive.read_bytes()
    monkeypatch.setattr(ingest, "ARCHIVE_SIZE", len(data))
    monkeypatch.setattr(
        ingest, "ARCHIVE_SHA256", "0" * 64 if tamper else hashlib.sha256(data).hexdigest()
    )
    monkeypatch.setattr(
        ingest,
        "METADATA_FILES",
        {
            name: (len(name), hashlib.sha256(name.encode()).hexdigest())
            for name in ingest.METADATA_FILES
        },
    )
    calls: list[str] = []

    def download(filename: str, directory: Path) -> Path:
        calls.append(filename)
        target = directory / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data if filename == "data.zip" else filename.encode())
        return target

    return download, calls


def test_ingest_publishes_once_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    download, calls = _fake_source(tmp_path, monkeypatch)
    root = tmp_path / "raw"

    report = ingest.ingest(root, download)

    final = root / "plantvillage" / ingest.REVISION
    assert report["status"] == "ingested"
    assert report["images"] == {"color": 1, "segmented": 1}
    assert (final / "splits/color_train.txt").read_text() == "splits/color_train.txt"
    assert "plant_village.py" not in calls
    assert sorted(p.name for p in root.iterdir()) == ["plantvillage"]  # staging removed

    calls.clear()
    assert ingest.ingest(root, download)["status"] == "already_present"
    assert calls == []


def test_ingest_extracts_nothing_when_hash_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    download, _ = _fake_source(tmp_path, monkeypatch, tamper=True)
    root = tmp_path / "raw"

    with pytest.raises(IngestError, match="sha256"):
        ingest.ingest(root, download)
    assert not (root / "plantvillage").exists()
    assert list(root.iterdir()) == []


@pytest.mark.parametrize("name", sorted(ingest.METADATA_FILES))
def test_ingest_publishes_nothing_when_metadata_differs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    download, _ = _fake_source(tmp_path, monkeypatch)
    size, _ = ingest.METADATA_FILES[name]
    monkeypatch.setitem(ingest.METADATA_FILES, name, (size, "0" * 64))
    root = tmp_path / "raw"

    with pytest.raises(IngestError, match=f"{name}: sha256"):
        ingest.ingest(root, download)
    assert list(root.iterdir()) == []


def test_ingest_extracts_the_bytes_it_verified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    download, _ = _fake_source(tmp_path, monkeypatch)
    real_verify = ingest.verify_stream

    def verify_then_swap(stream: io.BufferedReader, name: str, *, size: int, sha256: str) -> None:
        real_verify(stream, name, size=size, sha256=sha256)
        path = Path(stream.name)
        path.unlink()  # replace by path after the check, as an attacker would
        _zip(path, [("raw/color/A/evil.JPG", b"evil")])

    monkeypatch.setattr(ingest, "verify_stream", verify_then_swap)
    root = tmp_path / "raw"

    ingest.ingest(root, download)
    final = root / "plantvillage" / ingest.REVISION
    assert not (final / "raw/color/A/evil.JPG").exists()
    assert (final / "raw/color/A/1.JPG").read_bytes() == b"img1"
    assert (final / "README.md").read_bytes() == b"README.md"


def test_main_reports_a_corrupt_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def corrupt(_: Path) -> dict[str, object]:
        raise zipfile.BadZipFile("Bad CRC-32")

    monkeypatch.setattr(ingest, "ingest", corrupt)

    assert ingest.main([str(tmp_path)]) == 1
    assert "Bad CRC-32" in capsys.readouterr().err
