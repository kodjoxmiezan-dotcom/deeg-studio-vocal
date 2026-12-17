import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import autocorrection as a
import missions_creatives as m

def opinion(flag=False,unknown=False):
    return {"vision":{"state":"avis_indicatif","result":{
        "continuite":"a_verifier" if flag else "coherente",
        "tenues":"inobservables" if unknown else "coherentes",
        "coherence":"coherente","correction":"Keep the shirt unchanged."}}}

def test_comparison():
    assert a.comparable(opinion(True),opinion())
    assert not a.comparable(opinion(True),opinion(True))
    assert not a.comparable(opinion(True),opinion(unknown=True))
    assert not a.comparable(opinion(True),{"vision":{"state":"non_confirme"}})

def test_bounded_persistent_corrections(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    files={}
    for name in ("original","ref","bad","good","corrected"):
        p=tmp_path/(name+".mp4");p.write_bytes(name.encode());files[name]=str(p)
    monkeypatch.setattr(a.pm,"resolve_asset",lambda x:files[x])
    calls=[];edits=[]
    def inspect(path,model,brief,consent):
        return opinion(path==files["bad"]),None
    monkeypatch.setattr(a.quality,"inspect_video",inspect)
    monkeypatch.setattr(a.cinema,"check_clip",lambda *args:None)
    def revise(current,candidate,start,end,consent):
        edits.append((current,candidate,start,end))
        return files["corrected"],{"audio_packets_preserved":True},None
    monkeypatch.setattr(a.revision,"replace",revise)
    rec={"id":"a"*32,"quality":{"model":"local","repair":True},"spec":{"video":"local"},
         "brief":"Clip scolaire ivoirien","count":4,"duration":12,"stages":{},"jobs":{}}
    plan={"continuity":"Same shirt","scenes":[{"image":"School","motion":"Dance"}]*4}
    def generate(*args):
        calls.append(args[1]);return "good"
    assert a.review(rec,plan,["ref"]*4,["bad"]*4,files["original"],m.stage,generate)==files["corrected"]
    assert calls==["correction-video-0","correction-video-1"]
    assert len(edits)==2 and edits[0][2:]==(0,3) and edits[1][2:]==(3,6)
    assert rec["quality_summary"]["state"]=="validation_humaine_requise"
    assert a.review(rec,plan,["ref"]*4,["bad"]*4,files["original"],m.stage,generate)==files["corrected"]
    assert len(calls)==2 and len(edits)==2
    assert Path(files["original"]).read_bytes()==b"original"

def test_reject_uncertain_candidate(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    p=tmp_path/"original.mp4";p.write_bytes(b"original")
    rec={"id":"b"*32,"quality":{"model":"local","repair":True},"spec":{"video":"local"},
         "brief":"Clip","count":2,"duration":6,"stages":{},"jobs":{}}
    monkeypatch.setattr(a.pm,"resolve_asset",lambda x:str(p))
    monkeypatch.setattr(a.quality,"inspect_video",lambda *args:(opinion(True),None))
    monkeypatch.setattr(a.cinema,"check_clip",lambda *args:None)
    def pending(*args):raise m.Pending("En cours")
    with pytest.raises(m.Pending):a.review(rec,{"continuity":"","scenes":[{"image":"a","motion":"b"}]*2},["ref"]*2,["bad"]*2,str(p),m.stage,pending)
    assert rec["stages"]["correction-generation-0"]["status"]=="echec"
    assert "correction-decision-0" not in rec["stages"]
