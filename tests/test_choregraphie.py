import sys
from pathlib import Path
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import choregraphie as d
import personnages_prives as a
import comfy_studio as c

def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(d.c,"OUT",tmp_path/"out")
    pic=tmp_path/"ref.png";Image.new("RGB",(160,240),"blue").save(pic)
    key=a.create("Personnage test","eleve-f",True)
    a.variant(key,"scolaire-f",pic,True)
    a.variant(key,"choreo-f",pic,True)
    return key,pic

def test_variants(tmp_path,monkeypatch):
    key,pic=setup(tmp_path,monkeypatch)
    assert len(a.variants(key))==2
    with pytest.raises(ValueError):a.variant(key,"choreo-f",pic,True)
    with pytest.raises(ValueError):a.variant(key,"scolaire-g",pic,True)
    with pytest.raises(ValueError):a.variant(key,"sport",pic,False)
    path=a.resolve(key,"choreo-f")
    path.write_bytes(b"changed")
    with pytest.raises(ValueError):a.resolve(key,"choreo-f")

def test_dance(tmp_path,monkeypatch):
    actor,pic=setup(tmp_path,monkeypatch)
    wav=tmp_path/"music.wav"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=7",str(wav)])
    clip=tmp_path/"clip.mp4"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=160x240:rate=25","-t","6","-c:v","libx264",str(clip)])
    profile={"kind":"video","purpose":"dance","graph":{"1":{"class_type":"Test","inputs":{"image":"","audio":"","prompt":"","duration":5}}},
             "bindings":{"reference":["1","image"],"audio_reference":["1","audio"],"prompt":["1","prompt"],"duration":["1","duration"]}}
    c.write_json(c.root()/"profils"/"dance-test.json",profile)
    monkeypatch.setattr(c,"validate_profile",lambda *args:{"compatible_noeuds":True})
    calls=[]
    def submit(*args,**kwargs):
        calls.append(args)
        assert d.cinema.probe(kwargs["audio_reference"],"audio")==pytest.approx(5)
        return "test-job"
    monkeypatch.setattr(c,"submit",submit)
    polls=[]
    def collect(*args):
        polls.append(1)
        return ("attente",[]) if len(polls)==1 else ("terminé",[str(clip)])
    monkeypatch.setattr(c,"collect",collect)
    with pytest.raises(ValueError):d.create(actor,"choreo-f",wav,0,5,"dance-test","",False)
    key=d.create(actor,"choreo-f",wav,1,5,"dance-test","side steps",True)
    assert d.execute(key)["state"]=="attente"
    r=d.execute(key)
    assert r["state"]=="a_valider",r
    assert len(calls)==1
    assert d.cinema.probe(r["output"],"audio")==pytest.approx(5,abs=.12)
    assert d.cinema.probe(r["output"],"video")==pytest.approx(5,abs=.12)
    assert r["report"]["synchronisation_rythmique"]=="non mesuree"
    with pytest.raises(ValueError):d.validate(key,False)
    assert d.validate(key,True)["state"]=="valide"

def test_uncertain(tmp_path,monkeypatch):
    actor,pic=setup(tmp_path,monkeypatch)
    key="a"*32
    d.write({"id":key,"state":"soumission_incertaine"})
    with pytest.raises(ValueError,match="Vérifiez"):d.execute(key)
