"""Create and verify a local SHA-256 inventory of an immutable raw data directory."""

import argparse
import hashlib
import os
import sys
from pathlib import Path
from stat import S_ISREG
from typing import Annotated

from pydantic import BaseModel, Field

from deeplearning_redes_neurais._local_files import publish_new_file

Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class FileEntry(BaseModel):
    path: str
    size: int = Field(ge=0)
    sha256: Sha256


def _raise_walk_error(error: OSError) -> None:
    raise error


def collect_manifest(root: Path) -> list[FileEntry]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Raw data root must be a directory")

    entries = []
    for directory, _, names in root.walk(on_error=_raise_walk_error):
        for name in names:
            path = directory / name
            if not S_ISREG(path.lstat().st_mode):
                raise ValueError("Raw data must contain only directories and regular files")
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as stream:
                before = os.fstat(stream.fileno())
                if not S_ISREG(before.st_mode):
                    raise ValueError("Raw data must contain only directories and regular files")
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
                after = os.fstat(stream.fileno())
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise ValueError("Raw data changed during hashing")
                size = after.st_size
            entries.append(
                FileEntry(path=path.relative_to(root).as_posix(), size=size, sha256=digest)
            )
    return sorted(entries, key=lambda entry: entry.path)


class DataManifest(BaseModel):
    files: list[FileEntry]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "verify"))
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    root: Path = args.root
    destination: Path = args.manifest

    if destination.resolve().is_relative_to(root.resolve()):
        parser.error("The manifest must be stored outside the raw data directory")

    try:
        current = DataManifest(files=collect_manifest(root))
        if args.operation == "create":
            contents = (current.model_dump_json(indent=2) + "\n").encode("utf-8")
            publish_new_file(destination, contents)
        elif current != DataManifest.model_validate_json(destination.read_bytes()):
            print("Raw data differs from the manifest", file=sys.stderr)
            return 1
    except OSError as error:
        print(f"Manifest operation failed: {error.strerror}", file=sys.stderr)
        return 1
    except ValueError:
        print("Invalid raw data directory or manifest", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
