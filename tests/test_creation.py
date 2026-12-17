from pathlib import Path
import shutil
import sys
import wave

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import creation as c


@pytest.fixture
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "OUT", tmp_path)
    return tmp_path


def test_audio_et_bibliotheque(out):
    for style in c.STYLES:
        track = c.composer(style, 120, 4, 42)
        with wave.open(track) as audio:
            assert audio.getnframes() == 8 * audio.getframerate()
    assert len(c.catalogue("Audio", "MUSIQUE")) == 3
    assert c.retrouver(c.catalogue()[0])
    assert c.retrouver("../scripts/creation.py") is None
    assert c.catalogue("Images") == []


def test_affiche(out):
    path = c.affiche("La lagune", "Lagune", "Portrait")
    with c.Image.open(path) as art:
        assert art.size == (900,1600)
    assert len(c.catalogue("Images")) == 1
    with pytest.raises(ValueError):
        c.affiche("", "Lagune", "Portrait")


def test_image_sans_modele(out, monkeypatch):
    monkeypatch.setattr(c, "MODEL", out)
    with pytest.raises(ValueError, match="absent"):
        c.illustrer("Lagune", 42)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg requis")
def test_avatar(out):
    track = c.composer("Kalimba", 150, 4, 1)
    path = c.animer(track, "Océan")
    assert Path(path).stat().st_size > 1024
    assert len(c.catalogue("Vidéos")) == 1
    assert not list(out.rglob("*.tmp"))
