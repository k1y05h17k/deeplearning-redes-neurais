import hashlib
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from deeplearning_redes_neurais import weights
from deeplearning_redes_neurais.weights import WeightsError, fetch, verified_copy

CONTENTS = b"synthetic weights"


@pytest.fixture(autouse=True)
def _pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(weights, "SIZE", len(CONTENTS))
    monkeypatch.setattr(weights, "SHA256", hashlib.sha256(CONTENTS).hexdigest())


def _refuse(url: str, limit: int) -> bytes:
    raise AssertionError("unexpected download")


def test_fetch_downloads_once_from_the_fixed_url(tmp_path: Path) -> None:
    requests = []

    def get(url: str, limit: int) -> bytes:
        requests.append((url, limit))
        return CONTENTS

    target = fetch(tmp_path / "pretrained", get)

    assert target.read_bytes() == CONTENTS
    assert requests == [(weights.URL, len(CONTENTS))]
    assert fetch(tmp_path / "pretrained", _refuse) == target


@pytest.mark.parametrize("contents", [b"", CONTENTS + b"x", b"Synthetic weights"])
def test_fetch_publishes_nothing_unverified(tmp_path: Path, contents: bytes) -> None:
    with pytest.raises(WeightsError):
        fetch(tmp_path, lambda url, limit: contents)
    assert not list(tmp_path.iterdir())


def test_an_altered_file_is_neither_kept_nor_loaded(tmp_path: Path) -> None:
    path = fetch(tmp_path, lambda url, limit: CONTENTS)
    path.write_bytes(b"Synthetic weights")

    with pytest.raises(WeightsError, match="sha256"):
        fetch(tmp_path, _refuse)
    with pytest.raises(WeightsError, match="sha256"), verified_copy(path):
        raise AssertionError("loaded an altered file")


def test_verified_copy_is_removed_after_use(tmp_path: Path) -> None:
    path = fetch(tmp_path, lambda url, limit: CONTENTS)
    with verified_copy(path) as copy:
        assert copy != path and copy.suffix == ".h5" and copy.read_bytes() == CONTENTS
    assert not copy.exists()
    with pytest.raises(WeightsError, match="weights-ingest"), verified_copy(tmp_path / "no.h5"):
        pass


def test_source_is_https_and_redirects_are_refused() -> None:
    assert weights.URL.startswith("https://storage.googleapis.com/tensorflow/")
    with pytest.raises(WeightsError, match="redirected"):
        weights._NoRedirect().redirect_request()


def test_a_file_of_another_size_is_refused_before_being_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = fetch(tmp_path, lambda url, limit: CONTENTS)
    path.write_bytes(CONTENTS * 1000)

    def refuse_read(self: Path) -> bytes:
        raise AssertionError("read a file of the wrong size")

    monkeypatch.setattr(Path, "read_bytes", refuse_read)
    with pytest.raises(WeightsError, match="bytes, expected"):
        fetch(tmp_path, _refuse)
    with pytest.raises(WeightsError, match="bytes, expected"), verified_copy(path):
        raise AssertionError("loaded a file of the wrong size")


def test_nothing_is_downloaded_into_a_read_only_directory(tmp_path: Path) -> None:
    directory = tmp_path / "pretrained"
    directory.mkdir()
    directory.chmod(0o555)
    try:
        with pytest.raises(WeightsError, match="not writable"):
            fetch(directory, _refuse)
    finally:
        directory.chmod(0o755)
    assert not list(directory.iterdir())


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/file")
            self.end_headers()
            return
        body = b"x" * 100
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def server() -> Iterator[str]:
    httpd = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_download_reads_at_most_one_byte_past_the_limit(server: str) -> None:
    assert weights.download(f"{server}/file", 10) == b"x" * 11
    assert weights.download(f"{server}/file", 1000) == b"x" * 100


def test_download_refuses_a_redirect(server: str) -> None:
    with pytest.raises(WeightsError, match="redirected"):
        weights.download(f"{server}/redirect", 1000)


def test_download_has_a_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[object] = []

    class Opener:
        def open(self, url: str, timeout: float) -> object:
            seen.append(timeout)
            raise OSError("stop")

    monkeypatch.setattr(weights.urllib.request, "build_opener", lambda *handlers: Opener())
    with pytest.raises(OSError, match="stop"):
        weights.download(weights.URL, 10)
    assert seen == [60]


def test_main_reports_the_verified_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(weights, "fetch", lambda directory: fetch(directory, lambda u, n: CONTENTS))
    assert weights.main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == (
        f"{tmp_path / weights.FILENAME}: {len(CONTENTS)} bytes, sha256 {weights.SHA256}\n"
    )


@pytest.mark.parametrize("error", [WeightsError("bad file"), OSError("no route")])
def test_main_fails_with_a_message(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
) -> None:
    def fail(directory: Path) -> Path:
        raise error

    monkeypatch.setattr(weights, "fetch", fail)
    assert weights.main([str(tmp_path)]) == 1
    assert capsys.readouterr().err == f"weights: {error}\n"


def test_a_file_of_the_wrong_size_is_reported_by_size() -> None:
    with pytest.raises(WeightsError, match=f"5 bytes, expected {weights.SIZE}"):
        weights.verify(b"short")


def test_main_does_not_hide_unexpected_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(directory: Path) -> Path:
        raise RuntimeError("bug")

    monkeypatch.setattr(weights, "fetch", fail)
    with pytest.raises(RuntimeError, match="bug"):
        weights.main([str(tmp_path)])
