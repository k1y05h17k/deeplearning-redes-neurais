"""Fetch and verify the ImageNet weights of ResNet50 (T-023, ENG-SEC-006).

The file is data: it is checked against a pinned size and SHA-256 before being published, and again
before every load, always into an architecture built by our own code.

Usage (inside the `weights-net` service): python -m deeplearning_redes_neurais.weights <directory>
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

from deeplearning_redes_neurais._local_files import publish_new_file

FILENAME = "resnet50_weights_tf_dim_ordering_tf_kernels_notop.h5"
URL = f"https://storage.googleapis.com/tensorflow/keras-applications/resnet/{FILENAME}"
# Pinned from the single authorized download (2026-11-23), whose MD5 matched the one Keras publishes
# for this file (4d473c1dd8becc155b73f8504c6f6626).
SIZE = 94_765_736
SHA256 = "66c8b43daff3fcc15bc4f30e3d2a167e21a14d9c9598a5394e5516471f4af504"
_TIMEOUT_SECONDS = 60

Downloader = Callable[[str, int], bytes]


class WeightsError(RuntimeError):
    """The weights are missing or are not the pinned file."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        raise WeightsError("the source redirected the download")


def download(url: str, limit: int) -> bytes:
    """Read at most `limit` bytes plus one, so that a larger file is noticed and not stored."""
    opener = urllib.request.build_opener(_NoRedirect)
    with opener.open(url, timeout=_TIMEOUT_SECONDS) as response:
        contents: bytes = response.read(limit + 1)
    return contents


def verify(contents: bytes) -> None:
    if len(contents) != SIZE:
        raise WeightsError(f"{FILENAME}: {len(contents)} bytes, expected {SIZE}")
    digest = hashlib.sha256(contents).hexdigest()
    if digest != SHA256:
        raise WeightsError(f"{FILENAME}: sha256 {digest} differs from the pinned {SHA256}")


def _read_pinned(path: Path) -> bytes:
    """Read a local file only if its size is the pinned one, so a huge file is never loaded."""
    size = path.stat().st_size
    if size != SIZE:
        raise WeightsError(f"{FILENAME}: {size} bytes, expected {SIZE}")
    contents = path.read_bytes()
    verify(contents)
    return contents


def fetch(directory: Path, get: Downloader = download) -> Path:
    """Download the pinned file once; an existing file is verified and kept.

    The directory must be writable before anything is downloaded, so a failed run does not repeat
    the download.
    """
    target = directory / FILENAME
    if target.exists():
        _read_pinned(target)
        return target
    directory.mkdir(parents=True, exist_ok=True)
    if not os.access(directory, os.W_OK):
        raise WeightsError(f"{directory} is not writable; nothing was downloaded")
    contents = get(URL, SIZE)
    verify(contents)
    publish_new_file(target, contents)
    return target


@contextmanager
def verified_copy(path: Path) -> Iterator[Path]:
    """Give a temporary copy of the verified bytes: what was checked is what is loaded."""
    if not path.is_file():
        raise WeightsError(f"{path} not found; run `make weights-ingest`")
    contents = _read_pinned(path)
    with NamedTemporaryFile(suffix=".h5", delete_on_close=False) as temporary:
        temporary.write(contents)
        temporary.close()
        yield Path(temporary.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="e.g. artifacts/pretrained")
    args = parser.parse_args(argv)
    try:
        path = fetch(args.directory)
    except (WeightsError, OSError) as error:
        print(f"weights: {error}", file=sys.stderr)
        return 1
    print(f"{path}: {SIZE} bytes, sha256 {SHA256}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
