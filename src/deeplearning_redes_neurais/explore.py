"""Exploration copy for the local JupyterLab (T-022a): a sample of color train and val images.

The `lab` container mounts this copy instead of `data/raw`, so no test image can be read there
(Gate 8, ADR-0006). Test and excluded rows are dropped before any file is opened.

Usage: python -m deeplearning_redes_neurais.explore build <split.csv> <dataset> <out>
       python -m deeplearning_redes_neurais.explore verify <split.csv> <out>
"""

from __future__ import annotations

import argparse
import hashlib
import os
import random
import shutil
import sys
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from deeplearning_redes_neurais._local_files import publish_new_file
from deeplearning_redes_neurais.pipeline import load_split
from deeplearning_redes_neurais.splits import TRAIN, VAL, Row, read_csv, write_csv

SPLITS = (TRAIN, VAL)
VARIANT = PurePosixPath("raw/color")
INDEX = "explore.csv"
PER_CLASS = 16
SEED = 42


class ExploreError(ValueError):
    """The exploration copy would hold something other than color train and val images."""


def select(rows: Sequence[Row], per_class: int = PER_CLASS, seed: int = SEED) -> list[Row]:
    """Up to `per_class` rows of each class in train and in val, the same for the same seed."""
    if per_class < 1:
        raise ExploreError("per_class must be at least 1")
    groups: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for row in rows:
        if row.split in SPLITS:
            groups[(row.split, row.class_name)].append(row)
    chosen: list[Row] = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda row: row.path)
        # Reproducible sampling for display, not security.
        chosen += random.Random(f"{seed}:{key[0]}:{key[1]}").sample(  # noqa: S311
            group, min(per_class, len(group))
        )
    return sorted(chosen, key=lambda row: (row.split, row.class_name, row.path))


def destination(row: Row) -> PurePosixPath:
    """Where a row is copied, refusing anything outside color train and val."""
    path = PurePosixPath(row.path)
    if row.split not in SPLITS:
        raise ExploreError(f"{row.path}: split {row.split} is not explored")
    if path.parent.parent != VARIANT or path.parent.name != row.class_name or ".." in path.parts:
        raise ExploreError(f"{row.path}: not a color image of class {row.class_name}")
    return PurePosixPath(row.split, row.class_name, path.name)


def build(rows: Sequence[Row], dataset: Path, out: Path) -> int:
    """Copy the rows into a new directory `out`, checking each sha256. Returns the image count."""
    if out.exists():
        raise ExploreError(f"{out} already exists; remove it to build it again")
    targets = [(row, destination(row)) for row in rows]
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = out.with_name(f".staging-{out.name}")
    staging.mkdir()
    try:
        for row, target in targets:
            data = (dataset / row.path).read_bytes()
            if hashlib.sha256(data).hexdigest() != row.sha256:
                raise ExploreError(f"{row.path} does not match the split's sha256")
            (staging / target).parent.mkdir(parents=True, exist_ok=True)
            publish_new_file(staging / target, data)
        with (staging / INDEX).open("x", encoding="utf-8", newline="") as stream:
            write_csv(list(rows), stream)
        os.rename(staging, out)
    except BaseException:
        shutil.rmtree(staging)
        raise
    return len(targets)


def check_copy(out: Path) -> list[Row]:
    """Rows of a copy whose entries are exactly its index: color train and val images only.

    Only the index at the root, its images and their folders may exist: no other file, folder or
    link, whatever its name.
    """
    if (out / INDEX).is_symlink():
        raise ExploreError(f"{out / INDEX} is not a regular file or folder")
    rows = read_csv(out / INDEX)
    files = {destination(row) for row in rows}
    expected = {str(path) for path in files} | {
        str(parent) for path in files for parent in path.parents if parent != PurePosixPath(".")
    }
    found = set()
    for path in out.rglob("*"):
        if path == out / INDEX:
            continue
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ExploreError(f"{path} is not a regular file or folder")
        found.add(str(PurePosixPath(path.relative_to(out))))
    if found != expected:
        raise ExploreError(f"{out} differs from its index: {sorted(found ^ expected)[:5]}")
    return rows


def verify(split: Sequence[Row], out: Path) -> list[Row]:
    """Check a copy against the versioned split: every image is the train or val row it claims.

    Run before the lab starts: the copy stays writable from the host and the `dev` container.
    """
    rows = check_copy(out)
    known = {row.path: row for row in split}
    for row in rows:
        if known.get(row.path) != row:
            raise ExploreError(f"{row.path} differs from the versioned split")
        data = (out / str(destination(row))).read_bytes()
        if hashlib.sha256(data).hexdigest() != row.sha256:
            raise ExploreError(f"{row.path} does not match the split's sha256")
    return rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m deeplearning_redes_neurais.explore")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("build", help="copy a sample of color train and val images")
    command.add_argument("split", type=Path)
    command.add_argument("dataset", type=Path)
    command.add_argument("out", type=Path)
    command.add_argument("--per-class", type=int, default=PER_CLASS)
    command.add_argument("--seed", type=int, default=SEED)
    command = commands.add_parser("verify", help="check a copy against the versioned split")
    command.add_argument("split", type=Path)
    command.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    try:
        split = load_split(args.split)
        if args.command == "build":
            count = build(select(split, args.per_class, args.seed), args.dataset, args.out)
        else:
            count = len(verify(split, args.out))
    except (ExploreError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"{count} images in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
