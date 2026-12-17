import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import validation_mobile as v
import serveur_mobile as s
import collaboration as share
import montage as m

def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(v.c,"OUT",tmp_path/"out")
    v.c.OUT.mkdir()
    path=v.c.OUT/"clip.mp4"
    m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=red:s=160x90:r=25","-t","1","-c:v","libx264",str(path)])
    state={"state":"a_valider","output":str(path)}
    def validate(key):state["state"]="valide";return state
    monkeypatch.setattr(v.queue,"KINDS",{"creative":SimpleNamespace(read=lambda key:state,validate=validate)})
    return path,state

def test_review(tmp_path,monkeypatch):
    path,state=setup(tmp_path,monkeypatch)
    with pytest.raises(ValueError):v.publish("creative","a"*32,"Film",False)
    key=v.publish("creative","a"*32,"Film",True)
    secret=share.new_token()
    server=s.server("127.0.0.1",0,secret)
    th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
    base=f"http://127.0.0.1:{server.server_port}"
    def call(route,data=None,auth=True):
        headers={"Authorization":"Bearer "+secret} if auth else {}
        with urlopen(Request(base+route,data=data,headers=headers),timeout=5) as res:return res.read()
    try:
        assert b"STUDIO" in call("/",auth=False)
        with pytest.raises(HTTPError) as err:call("/api/reviews",auth=False)
        assert err.value.code==401
        row=json.loads(call("/api/reviews"))[0]
        assert set(row)=={"id","title","size","digest","state","created"}
        assert call("/api/reviews/"+key+"/video")==path.read_bytes()
        route="/api/reviews/"+key+"/decision"
        with pytest.raises(HTTPError) as err:call(route,json.dumps({"digest":"wrong","decision":"approved"}).encode())
        assert err.value.code==409
        assert json.loads(call(route,json.dumps({"digest":row["digest"],"decision":"approved"}).encode()))["state"]=="approved"
        assert state["state"]=="a_valider"
        with pytest.raises(ValueError):v.apply(key,False)
        original=path.read_bytes();path.write_bytes(b"changed")
        with pytest.raises(ValueError):v.apply(key,True)
        path.write_bytes(original);v.apply(key,True)
        assert state["state"]=="valide"
        with pytest.raises(ValueError):v.decide(key,row["digest"],"changes")
        v.revoke(key,True)
        assert json.loads(call("/api/reviews"))==[]
        with pytest.raises(HTTPError):call("/api/reviews/"+key+"/video")
    finally:
        server.shutdown();server.server_close();th.join(timeout=5)

def test_private_path(tmp_path,monkeypatch):
    path,state=setup(tmp_path,monkeypatch)
    outside=tmp_path/"private.mp4";outside.write_bytes(path.read_bytes())
    state["output"]=str(outside)
    with pytest.raises(ValueError):v.publish("creative","a"*32,"Privé",True)
    with pytest.raises(ValueError):s.server("0.0.0.0",0,share.new_token())
