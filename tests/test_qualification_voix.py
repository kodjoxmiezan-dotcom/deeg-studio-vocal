from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qualification_voix as q
import montage as m

def test_style():
    assert q.choose("Présente un tournoi de philosophie")=="animation"
    assert q.choose("Narration calme pour un jeu")=="calme"
    assert q.choose("Un cours de philosophie")=="calme"
    assert q.choose("Quiz","calme")=="calme"
    assert q.choose("Documentaire","animation")=="animation"
    with pytest.raises(ValueError):
        q.choose("Test","inconnu")

def test_qualification(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    wav=tmp_path/"test.wav"
    m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=160:duration=2",str(wav)])
    monkeypatch.setattr(q.v,"preferred",lambda style:wav)
    calls=[]
    monkeypatch.setattr(q.cast,"speak",lambda key,text,ok:calls.append(key) or str(wav))
    with pytest.raises(ValueError):
        q.qualify(False)
    report,files,path=q.qualify(True)
    assert len(files)==5 and Path(path).is_file()
    assert len(calls)==5
    assert calls==["personnelle","personnelle-animation","personnelle","personnelle-animation","personnelle"]
    assert report["essais"][0]["synthese"]["pitch_median_hz"]==pytest.approx(160,abs=5)
    assert report["etat"]=="a_ecouter"
    assert report["essais"][0]["identite_et_expressivite"]=="ecoute_humaine_requise"

def test_missing_style(monkeypatch):
    def missing(style):
        raise ValueError("absent")
    monkeypatch.setattr(q.v,"preferred",missing)
    with pytest.raises(ValueError):
        q.key_for("Animateur de jeu")
