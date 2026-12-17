import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import voix_afrique as v
import casting_heritage as cast
import qualification_voix as q
import montage as m
import creation as c

def test_registry(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUT",tmp_path/"out")
    src=tmp_path/"source.wav"
    m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=220:duration=12",str(src)])
    assert v.inventory()["homologuees"]==0
    with pytest.raises(ValueError):v.enroll("AF-CI-01","Test","speaker-1",src,0,"Accord test",True,True,False)
    v.enroll("AF-CI-01","Test","speaker-1",src,0,"Accord test",True,True,True)
    assert v.inventory()["homologuees"]==0
    with pytest.raises(ValueError):v.resolve("AF-CI-01")
    monkeypatch.setattr(cast,"synthesize_reference",lambda *a:str(src))
    monkeypatch.setattr(q,"acoustic",lambda *a:{"rms_dbfs":-18,"clipping_fraction":0,"voiced_windows":200})
    r,sample=v.qualify("AF-CI-01",True)
    with pytest.raises(ValueError):v.approve("AF-CI-01","0"*64,True)
    v.approve("AF-CI-01",r["sample_sha256"],True)
    assert v.inventory()["homologuees"]==1
    request={"pays":"Côte d’Ivoire","usage":"narration calme","profil":"masculin"}
    assert v.select([request])==["AF-CI-01"]
    with pytest.raises(ValueError):v.select([request,request])
    assert any(k=="AF-CI-01" for _,k in cast.choices())
    v.revoke("AF-CI-01",True)
    assert v.inventory()["homologuees"]==0
    with pytest.raises(ValueError):v.qualify("AF-CI-01",True)
    with pytest.raises(ValueError):v.resolve("AF-CI-01")

def test_distinct_speakers(monkeypatch):
    common={"pays":"Côte d’Ivoire","usage":"dialogue naturel","profil":"féminin"}
    monkeypatch.setattr(v,"available",lambda:[dict(common,id="a",speaker="same"),dict(common,id="b",speaker="same")])
    with pytest.raises(ValueError):v.select([common,common])
    monkeypatch.setattr(v,"available",lambda:[dict(common,id="a",speaker="same"),dict(common,id="b",speaker="other")])
    assert v.select([common,common])==["a","b"]
