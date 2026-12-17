from pathlib import Path
import json
import shutil
import sys
import wave

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import montage as m


def test_timeline():
    assert m.timeline(["a","b"], "2 1 2", "1 2 0,8", 4, 4, 5) == [
        ("b",25), ("a",50), ("b",50)]
    assert m.timeline(["a","b"], "", "", 4, 2, 0) == [("a",25), ("b",25)]


@pytest.mark.parametrize("order,lengths", [("3",""),("0",""),("1 2","1"),("1","nan"),("1","-2")])
def test_refus(order, lengths):
    with pytest.raises(ValueError):
        m.timeline(["a","b"],order,lengths,4,0,0)


def test_srt(tmp_path):
    srt = tmp_path/"sous titres.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:03.125\nÉcole",encoding="utf-8-sig")
    text, last = m.captions(srt)
    assert "École" in text and last == 3.125
    srt.write_text("1\n00:00:05,000 --> 00:00:01,000\nErreur")
    with pytest.raises(ValueError):
        m.captions(srt)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg requis")
@pytest.mark.parametrize("ratio,tracks", [("Paysage 16:9",2),("Portrait 9:16",1),("Carré 1:1",0)])
def test_mp4(tmp_path, monkeypatch, ratio, tracks):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"sorties")
    image = tmp_path/"l'école.png"
    Image.new("RGB",(240,120),"teal").save(image)
    audio = tmp_path/"son.wav"
    with wave.open(str(audio),"wb") as f:
        f.setparams((1,2,8000,0,"NONE",""))
        f.writeframes(b"\x00\x00"*2400)
    srt = tmp_path/"test.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:00,920\nÉboulé",encoding="utf8")
    video, _ = m.export([image],audio if tracks==2 else None,audio if tracks else None,
                        srt if tracks else None, lengths="1",ratio=ratio)
    streams = json.loads(m.run(["ffprobe","-v","error","-show_streams","-of","json",video]))["streams"]
    assert [s["codec_name"] for s in streams] == ["h264","aac"]
    assert (streams[0]["width"],streams[0]["height"]) == m.FORMATS[ratio]
    assert all(abs(float(s["duration"])-1)<.05 for s in streams)
    assert m.c.retrouver(m.c.catalogue("Vidéos")[0]) == video
