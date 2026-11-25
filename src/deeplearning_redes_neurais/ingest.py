"""Download PlantVillage at a pinned revision and extract it safely (ADR-0005, T-018).

Downloaded content is data, never code (GR-06): the source's loading script is not fetched, and
every file is checked against a pinned size and SHA-256 before anything is extracted. The result is
published in one rename to `<root>/plantvillage/<revision>/`, so a partial ingestion never looks
complete.

Usage (inside the `data-net` service): python -m deeplearning_redes_neurais.ingest data/raw
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import zipfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import BinaryIO

REPO_ID = "mohanty/PlantVillage"
REVISION = "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
ARCHIVE = "data.zip"
ARCHIVE_SHA256 = "fba30c6a7965e49be94b47a62f8aff6cfb1c35c27f475f22092b56db41745e84"
ARCHIVE_SIZE = 2_184_723_441
# (size, sha256). Computed from the pinned revision, whose Git blob ids also matched (ADR-0005):
# the leaf map drives the leakage grouping, so it must not change silently.
METADATA_FILES: dict[str, tuple[int, str]] = {
    "README.md": (
        6_471,
        "9fbe34695a3f05583f47345e5174383226ecee9e7af9e21d979307771b2362fb",
    ),
    "leaf_grouping/leaf-map.json": (
        2_429_879,
        "3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b",
    ),
    "splits/color_train.txt": (
        4_151_500,
        "c43e0205b321d1c929116f5df1842348ac1e5c4861306e081416785d3c439dbd",
    ),
    "splits/color_test.txt": (
        1_018_650,
        "7a7257dcb5f9456feae6ae81248d29c28f45dc4cd41a00c13a5c5c198c5f2f8b",
    ),
    "splits/grayscale_train.txt": (
        4_284_551,
        "a2b01878fbb5d39d48b9cd3a640019fd7ad2e5eea7d220ae769d189bb210e016",
    ),
    "splits/grayscale_test.txt": (
        1_102_819,
        "9db5d10f9fa67c97a2d423d2cf30081a1e2328d89b15ba6881ca0641dcaa11cc",
    ),
    "splits/segmented_train.txt": (
        4_859_460,
        "00a8191aa230b0ee88ee75b9eebd101db53ce0b0f86d61e86dee899ca5e1b7f1",
    ),
    "splits/segmented_test.txt": (
        1_280_321,
        "f3b3c7e918cfe8515f9703f38497045d3bc9699e8fbdc896c5b1684c02f40d26",
    ),
}
# Generous bounds against archive bombs: the declared dataset is about 2.2 GB and 54k images
# per variant (ADR-0005).
MAX_MEMBERS = 250_000
MAX_UNCOMPRESSED_BYTES = 8 * 2**30
_CHUNK = 2**20

Downloader = Callable[[str, Path], Path]


class IngestError(RuntimeError):
    """The source content failed a safety or integrity check."""


def hub_download(filename: str, directory: Path) -> Path:
    """Fetch one file of the pinned revision into `directory` (no token, no telemetry)."""
    from huggingface_hub import hf_hub_download

    return Path(
        hf_hub_download(
            REPO_ID,
            filename,
            repo_type="dataset",
            revision=REVISION,
            local_dir=directory,
            token=False,
        )
    )


def verify_stream(stream: BinaryIO, name: str, *, size: int, sha256: str) -> None:
    """Check an open file against its pinned size and hash, then rewind it.

    Works on the open file, so the bytes used afterwards are the bytes that were checked.
    """
    actual_size = stream.seek(0, os.SEEK_END)
    if actual_size != size:
        raise IngestError(f"{name}: size {actual_size} differs from the pinned {size}")
    stream.seek(0)
    digest = hashlib.sha256()
    while chunk := stream.read(_CHUNK):
        digest.update(chunk)
    actual = digest.hexdigest()
    if actual != sha256:
        raise IngestError(f"{name}: sha256 {actual} differs from the pinned {sha256}")
    stream.seek(0)


def _member_path(info: zipfile.ZipInfo) -> PurePosixPath:
    name = info.filename
    if "\\" in name or "\x00" in name:
        raise IngestError(f"Unsafe archive entry name: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise IngestError(f"Unsafe archive entry path: {name!r}")
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise IngestError(f"Symbolic link in archive: {name!r}")
    return path


def safe_extract(
    archive: Path | BinaryIO,
    destination: Path,
    *,
    max_members: int = MAX_MEMBERS,
    max_bytes: int = MAX_UNCOMPRESSED_BYTES,
) -> int:
    """Extract regular files and directories only; return the number of files written.

    Every entry is validated before the first byte is written. Sizes are enforced on the bytes
    actually decompressed, not only on the sizes the archive declares.
    """
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        if len(members) > max_members:
            raise IngestError(f"Archive has {len(members)} entries (limit {max_members})")
        seen: set[str] = set()
        planned = []
        declared = 0
        for info in members:
            path = _member_path(info)
            key = str(path).casefold()
            if key in seen:
                raise IngestError(f"Duplicate archive entry: {info.filename!r}")
            seen.add(key)
            declared += info.file_size
            planned.append((info, path))
        if declared > max_bytes:
            raise IngestError(f"Archive declares {declared} bytes (limit {max_bytes})")

        written = 0
        files = 0
        for info, path in planned:
            target = destination.joinpath(*path.parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info) as source, target.open("xb") as sink:
                while chunk := source.read(_CHUNK):
                    written += len(chunk)
                    if written > max_bytes:
                        raise IngestError(f"Archive expands beyond {max_bytes} bytes")
                    sink.write(chunk)
            files += 1
    return files


def _count_images(root: Path) -> dict[str, int]:
    counts: Counter[str] = Counter()
    raw = root / "raw"
    if raw.is_dir():
        for variant in sorted(p for p in raw.iterdir() if p.is_dir()):
            counts[variant.name] = sum(1 for p in variant.rglob("*") if p.is_file())
    return dict(counts)


def ingest(root: Path, download: Downloader = hub_download) -> dict[str, object]:
    """Ingest the pinned revision under `root`; skip if it is already published."""
    final = root / "plantvillage" / REVISION
    if final.exists():
        return {"status": "already_present", "path": str(final), "images": _count_images(final)}

    staging = root / f".staging-plantvillage-{REVISION}"
    if staging.exists():
        shutil.rmtree(staging)  # leftover of an interrupted run; never published
    downloads = staging / "download"
    tree = staging / "tree"
    downloads.mkdir(parents=True)
    tree.mkdir()
    try:
        # Metadata first: it is small, so a mismatch fails before the 2.2 GB archive is fetched.
        for name, (size, sha256) in METADATA_FILES.items():
            target = tree / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with download(name, downloads).open("rb") as source:
                verify_stream(source, name, size=size, sha256=sha256)
                with target.open("xb") as sink:
                    shutil.copyfileobj(source, sink)
        with download(ARCHIVE, downloads).open("rb") as source:
            verify_stream(source, ARCHIVE, size=ARCHIVE_SIZE, sha256=ARCHIVE_SHA256)
            extracted = safe_extract(source, tree)
        final.parent.mkdir(parents=True, exist_ok=True)
        os.rename(tree, final)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return {
        "status": "ingested",
        "path": str(final),
        "repo_id": REPO_ID,
        "revision": REVISION,
        "archive_sha256": ARCHIVE_SHA256,
        "archive_files": extracted,
        "metadata_files": list(METADATA_FILES),
        "images": _count_images(final),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="raw data directory, e.g. data/raw")
    args = parser.parse_args(argv)
    try:
        report = ingest(args.root)
    except (IngestError, zipfile.BadZipFile) as exc:
        print(f"ingest: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
