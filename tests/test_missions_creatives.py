from pathlib import Path
import json
import sys
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import missions_creatives as m
import planificateur_ia as p

def sample(n,chant=True):
    return {"title":"École","style":"African acoustic pop","lyrics":"Apprendre ensemble" if chant else "",
            "continuity":"same blue classroom","scenes":[{"image":"a blue classroom","motion":"slow camera"} for _ in range(n)]}

def test_plan(monkeypatch):
    requests=[]
    def fake(route,body=None):
        requests.append((route,body))
        if route=="/api/tags":
            return {"models":[{"name":"local","size":10,"digest":"sha"},{"name":"other:cloud","size":10,"digest":"sha"}]}
        return {"message":{"content":json.dumps(sample(2))}}
    monkeypatch.setattr(p,"request",fake)
    assert p.models()==["local"]
    assert p.plan("Une chanson","local",2,10,True)["lyrics"]
    assert requests[-1][1]["format"]==p.SCHEMA
    with pytest.raises(ValueError):
        p.checked_plan(sample(2),1,True)
    with pytest.raises(ValueError):
        p.checked_plan(sample(2),2,False)
    with pytest.raises(ValueError):
        p.plan("Une chanson","other:cloud",2,10,True)

def test_creative_render(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    image=tmp_path/"scene.png"
    Image.new("RGB",(160,90),"teal").save(image)
    song=tmp_path/"song.wav"
    m.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=5",str(song)])
    monkeypatch.setattr(m.planner,"reviewed_plan",lambda *args:{"plan":sample(2),"reviews":[{"approved":True,"feedback":""}]})
    monkeypatch.setattr(m.c,"illustrer",lambda *args:str(image))
    m.comfy.write_json(m.comfy.root()/"profils"/"music.json",{
      "kind":"audio","graph":{"1":{"class_type":"AudioTest","inputs":{"text":"","lyrics":"","duration":5}}},
      "bindings":{"prompt":["1","text"],"lyrics":["1","lyrics"],"duration":["1","duration"]}})
    calls=[]
    def submit(*args):
        calls.append(args)
        return "job-id"
    monkeypatch.setattr(m.comfy,"submit",submit)
    monkeypatch.setattr(m.comfy,"collect",lambda *args:("Production récupérée",[str(song)]))
    key=m.create("Chanson sur l'école","local","Express",5,True,"SD-Turbo local","music","",True)
    rec=m.execute(key)
    assert rec["state"]=="a_valider",rec
    assert Path(rec["output"]).is_file()
    assert len(calls)==1 and calls[0][3]=="Apprendre ensemble"
    assert m.execute(key)["state"]=="a_valider"
    assert len(calls)==1
    assert m.estimate("Express",5,"SD-Turbo local","music","","local",True)["mesures"]==1
    assert m.validate(key)["state"]=="valide"

def test_uncertain_submission(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    rec={"id":"a"*32,"jobs":{}}
    calls=[]
    def fail(*args):
        calls.append(args)
        raise OSError("connection lost")
    monkeypatch.setattr(m.comfy,"submit",fail)
    with pytest.raises(OSError):
        m.generate(rec,"song","music","style","lyrics",42,10)
    assert m.read(rec["id"])["jobs"]["song"]["state"]=="soumission_incertaine"
    with pytest.raises(ValueError,match="incertaine"):
        m.generate(rec,"song","music","style","lyrics",42,10)
    assert len(calls)==1


def test_review_correction(monkeypatch):
    seen=[]
    def plan(*args):
        seen.append(args[-1])
        return sample(2)
    replies=iter([{"approved":False,"feedback":"Préciser les lieux."},
                  {"approved":True,"feedback":"Cohérent."}])
    monkeypatch.setattr(p,"plan",plan)
    monkeypatch.setattr(p,"review",lambda *args:next(replies))
    result=p.reviewed_plan("École","local",2,10,True)
    assert seen==["","Préciser les lieux."]
    assert len(result["reviews"])==2
