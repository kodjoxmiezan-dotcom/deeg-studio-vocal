from pathlib import Path
import sys
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import directeur_missions as d
import voix_privee as v

def test_real_mission(tmp_path,monkeypatch):
    monkeypatch.setattr(d.c,"OUT",tmp_path/"out")
    import hybride
    monkeypatch.setattr(hybride,"devices",lambda:[])
    pic=tmp_path/"photo.png"
    Image.new("RGB",(160,90),"teal").save(pic)
    song=tmp_path/"music.wav"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=3",str(song)])
    key=d.create("Clip illustré",d.MODES[0],"Rapide",2,[pic],song,True)
    rec=d.execute(key)
    assert rec["state"]=="a_valider",rec
    assert Path(rec["output"]).is_file()
    assert rec["stages"]["controle_technique"]["result"]["son"]["volume_moyen_db"]>-55
    assert d.estimate(d.MODES[0],"Rapide",2,1)["statut"]=="indicatif"
    assert d.validate(key)["state"]=="valide"
    assert d.execute(key)["state"]=="valide"

def test_blocked_mission(tmp_path,monkeypatch):
    monkeypatch.setattr(d.c,"OUT",tmp_path/"out")
    key=d.create("Chante avec ma voix",d.MODES[2],"Qualité",15,[],None,True)
    assert d.execute(key)["state"]=="bloque"
    with pytest.raises(ValueError):
        d.validate(key)

def test_voice_profile(tmp_path,monkeypatch):
    monkeypatch.setattr(d.c,"OUT",tmp_path/"out")
    ref=tmp_path/"voice.wav"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=220:duration=11",str(ref)])
    with pytest.raises(ValueError):
        v.enroll(ref,False)
    v.enroll(ref,True)
    assert v.preferred().is_file()
    assert not v.preferred().is_relative_to(d.c.OUT)
    v.revoke()
    with pytest.raises(ValueError):
        v.preferred()
