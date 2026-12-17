from pathlib import Path
import sys
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tableau as studio


def test_simulation_pixverse(tmp_path, monkeypatch):
    monkeypatch.setattr(studio.pix, "OUTPUT", tmp_path)
    monkeypatch.setattr(studio.pix, "appel_api", Mock(side_effect=AssertionError))
    args = ("Une forêt en été", "", 5, "360p", "16:9", 0, False, "")
    message, url, consent = studio.traiter_pix("simulation", *args)
    assert "25 crédits" in message and not url and not consent
    assert "Confirmez" in studio.traiter_pix("generation", *args)[0]


def test_dialogue_sans_envoi(monkeypatch):
    monkeypatch.setattr(studio, "synthese", Mock(side_effect=AssertionError))
    text = studio.pod.EXEMPLE.read_text(encoding="utf8")
    a, b = sorted(studio.pod.VOIX_FR)[:2]
    assert "Dialogue valide" in studio.examiner(text, a, b)
    assert "différentes" in studio.examiner(text, a, a)
    assert studio.produire_podcast(text, a, b, False)[1:] == (None, [], False)


def test_podcast_sans_reseau(monkeypatch, tmp_path):
    import pytest
    if not all(studio.shutil.which(cmd) for cmd in ("ffmpeg", "ffprobe")):
        pytest.skip("FFmpeg absent")

    async def tons(lines, a, b, folder):
        for i in range(len(lines)):
            studio.subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=duration=0.2", str(folder / f"{i}.mp3")], check=True)

    monkeypatch.setattr(studio, "OUT", tmp_path)
    monkeypatch.setattr(studio, "synthese", tons)
    a, b = sorted(studio.pod.VOIX_FR)[:2]
    result = studio.produire_podcast("ANIMATRICE: Bonjour.\nEXPERT: Bonsoir.", a, b, True)
    assert result[1] and len(result[2]) == 3
    assert all(Path(p).stat().st_size > 0 for p in result[2])
    assert not result[3]
