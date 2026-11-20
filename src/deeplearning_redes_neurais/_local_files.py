"""Exclusive publication of complete local files."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def publish_new_file(path: Path, contents: bytes) -> None:
    """Publish complete bytes without replacing an existing destination."""
    with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as temporary:
        temporary.write(contents)
        temporary.close()
        os.link(temporary.name, path)
