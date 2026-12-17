import sys
from pathlib import Path
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import regie_pedagogique as r
import scenarisation_pedagogique as s
from test_scenarisation_pedagogique import project

def test_regie(project,tmp_path,monkeypatch):
    key,_=project;mission="a"*32
    story,path=s.validate(key,s.prepare(key,"Enseignante","",125,3,True),True)
    monkeypatch.setattr(r.dr,"read",lambda *args:{"state":"preproduction_validee","story_path":path,"bank":"base"})
    monkeypatch.setattr(r.dr,"verify_project",lambda *args:None)
    monkeypatch.setattr(r.cinema,"profiles",lambda:["local"])
    monkeypatch.setattr(r.cinema.comfy,"profile",lambda *args:{"purpose":"dialogue"})
    monkeypatch.setattr(r.cinema,"fingerprint",lambda k:k*64)
    profile=r.cinema.comfy.root()/"profils"/"local.json";profile.parent.mkdir(parents=True);profile.write_text("{}")
    portraits=[]
    for i,color in enumerate(("red","blue","green")):
        f=tmp_path/f"{i}.png";Image.new("RGB",(64,64),color).save(f);portraits.append(str(f))
    x=r.initialize(key,mission,["a","b","c"],portraits,"local",True)
    assert len(x["phases"])==2
    with pytest.raises(ValueError):r.initialize(key,mission,["a","b","c"],portraits,"local",True)
    calls=[];lots={}
    def create(k,st,n,voices,images,profile,ok):
        calls.append(n);job=str(n)*32
        lots[job]={"brief":s.cinema_brief(k,st,n),"scripted_lines":s.spoken_batch(k,st,n),"voices":voices,"refs":x["voice_sha"],"portraits":x["portraits"],"profile":profile,"profile_sha":x["profile_sha"],"state":"valide"}
        return job
    monkeypatch.setattr(s,"cinema_batch",create)
    monkeypatch.setattr(r.cinema,"read",lambda j:lots[j])
    for n in (1,2):
        assert r.prepare_cinema(key,mission,n,True)==str(n)*32
        r.prepare_cinema(key,mission,n,True)
    assert calls==[1,2]
    with pytest.raises(ValueError):r.attach_cinema(key,mission,1,"2"*32,True)
    with pytest.raises(ValueError,match="manquant"):r.assemble(key,mission,1,True)
    activities={}
    monkeypatch.setattr(r.act,"read",lambda k,j:activities[j])
    for shot in story["shots"]:
        if shot["kind"]=="parole":continue
        job=f"{shot['id']:032x}"
        f=tmp_path/f"activity-{shot['id']}.mp4";f.write_bytes(str(shot["id"]).encode())
        activities[job]={"shot":shot["id"],"phase":shot["phase"],"frames":shot["frames"],"state":"valide","storyboard_sha256":x["storyboard_sha256"],"video":r.pm.store(f)}
        r.attach_activity(key,mission,job,True)
    mounted=[]
    def assemble(k,st,n,job,clips,*args):
        mounted.append(n);assert len(clips)==5
        v=tmp_path/f"film-{n}-{len(mounted)}.mp4";v.write_bytes(b"fixture")
        sub=v.with_suffix(".srt");sub.write_text("fixture")
        proof=v.with_suffix(".json");proof.write_text("{}")
        return str(v),str(sub),{},str(proof)
    monkeypatch.setattr(r.cap,"assemble",assemble)
    for n in (1,2):
        r.assemble(key,mission,n,True);r.assemble(key,mission,n,True)
    assert mounted==[1,2]
    with pytest.raises(ValueError,match="non qualifiée"):r.publish(key,mission,True)
    def review(k,story,film,report,notes,checks,ok):
        f=Path(film).with_suffix(".avis.json");f.write_text("fixture")
        return {"state":"avis_operateur_favorable"},str(f)
    monkeypatch.setattr(r.qual,"review",review)
    for n in (1,2):r.review(key,mission,n,"",["Conforme"]*6,True)
    published=[]
    monkeypatch.setattr(r.learn,"publish",lambda *args:published.append(args) or {"id":"release"})
    monkeypatch.setattr(r.learn,"load",lambda *args:{"id":"release"})
    assert r.publish(key,mission,True)["id"]=="release"
    r.publish(key,mission,True);assert len(published)==1
    old=next(v for v in activities.values() if v["phase"]==1)
    activities["replacement"]=dict(old)
    r.attach_activity(key,mission,"replacement",True)
    state,_,_=r.read(key,mission)
    assert "montage" not in state["phases"]["1"] and len(state["phases"]["1"]["history"])==1
    assert "montage" in state["phases"]["2"]
    with pytest.raises(ValueError):r.publish(key,mission,True)
    r.assemble(key,mission,1,True)
    assert mounted==[1,2,1]
