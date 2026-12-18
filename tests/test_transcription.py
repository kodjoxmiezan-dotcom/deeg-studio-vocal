import subprocess
from pathlib import Path
from types import SimpleNamespace as S
import sys
import wave
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import transcription as t

def test_srt():
    raw,txt=t.format_segments([S(start=0.1,end=1.234,text="Bonjour à tous."),
                               S(start=1.2,end=3.0,text="Voici notre cours.")])
    assert "00:00:00,100 --> 00:00:01,234" in raw
    assert "00:00:01,234 --> 00:00:03,000" in raw
    assert txt=="Bonjour à tous.\nVoici notre cours.\n"
    with pytest.raises(ValueError):
        t.format_segments([])
    with pytest.raises(ValueError):
        t.format_segments([S(start=3600,end=3601,text="Fin")])

def test_missing_model(tmp_path,monkeypatch):
    monkeypatch.setattr(t.c,"OUT",tmp_path/"out")
    assert t.installed()==[]
    with pytest.raises(ValueError):
        t.model_path("small")

def test_transcription_pipeline(tmp_path,monkeypatch):
    monkeypatch.setattr(t.c,"OUT",tmp_path/"out")
    model=tmp_path/".modeles"/"whisper"/"small"
    model.mkdir(parents=True)
    for f in t.REQUIRED:
        (model/f).touch()
    (model/"vocabulary.json").touch()
    wav=tmp_path/"test.wav"
    with wave.open(str(wav),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b"\0"*32000)
    def fake_engine(path,model,device,compute,language):
        assert path.is_file() and language=="fr" and device=="cpu"
        return "1\n00:00:00,000 --> 00:00:01,000\nBonjour\n","Bonjour\n","fr"
    monkeypatch.setattr(t,"run_model",fake_engine)
    _,srt,txt,_=t.transcribe(wav,"small","CPU","Français")
    assert Path(srt).is_file() and Path(txt).read_text(encoding="utf8")=="Bonjour\n"
    assert t.c.catalogue("Documents",".srt")

def test_official_tiny_layout(tmp_path,monkeypatch):
    monkeypatch.setattr(t.c,"OUT",tmp_path/"out")
    model=tmp_path/".modeles"/"whisper"/"tiny"
    model.mkdir(parents=True)
    for f in t.REQUIRED:
        (model/f).write_text("fixture")
    (model/"vocabulary.txt").write_text("fixture")
    assert t.model_path("tiny")==model
    (model/"tokenizer.json").unlink()
    with pytest.raises(ValueError):
        t.model_path("tiny")
