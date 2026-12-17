from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
import pytest
from scripts import ltx_studio as ltx


def test_simulation(monkeypatch):
    monkeypatch.setattr(ltx, "api", Mock(side_effect=AssertionError))
    assert "0.54 USD" in ltx.execute("Scène")[0]
    assert ltx.plan("Scène")[0] == "text-to-video"
    assert ltx.plan("Scène", "https://example.org/image.jpg")[0] == "image-to-video"


def test_refus(monkeypatch):
    monkeypatch.delenv("LTX_API_KEY", raising=False)
    with pytest.raises(ValueError, match="LTX_API_KEY"):
        ltx.execute("Scène", confirmed=True)
    for options in (dict(duration=3), dict(image="file:///secret"), dict(resolution="4K")):
        with pytest.raises(ValueError):
            ltx.plan("Scène", **options)


def test_generation(monkeypatch, tmp_path):
    monkeypatch.setenv("LTX_API_KEY", "fake")
    monkeypatch.setattr(ltx, "DEST", tmp_path)
    monkeypatch.setattr(ltx.time, "sleep", lambda _: None)
    api = Mock(side_effect=[{"id": "job-1"}, {"status": "pending"},
               {"status": "completed", "result": {"video_url": "https://example.org/out"}}])
    monkeypatch.setattr(ltx, "api", api)
    download = Mock(return_value=BytesIO(b"0000ftypmock"))
    monkeypatch.setattr(ltx, "urlopen", download)
    _, path = ltx.execute("Scène", confirmed=True)
    assert Path(path).read_bytes() == b"0000ftypmock"
    assert api.call_args.args[0] == "text-to-video/job-1"
    download.assert_called_once_with("https://example.org/out", timeout=120)
