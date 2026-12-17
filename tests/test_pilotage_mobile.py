import io
import json
import sys
import threading
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import pilotage_mobile as p
import serveur_mobile as server
import collaboration as share
import cloudflare_gratuit as cf

@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    config=tmp_path/"presets.json"
    config.write_text(json.dumps({"Clip local":{"model":"local","image":"SD-Turbo local",
        "music":"ACE Music local","video":"","chant":True,"personal_voice":False}}))
    monkeypatch.setenv("EBOULE_MOBILE_PRESETS",str(config))
    calls=[]
    monkeypatch.setattr(p.creative,"estimate",lambda *args:{"plans":2,"delai_secondes":None})
    monkeypatch.setattr(p.creative,"create",lambda *args:calls.append(args) or "b"*32)
    monkeypatch.setattr(p.creative,"read",lambda key:{"state":"prepare","stages":{}})
    monkeypatch.setattr(p.queue,"enqueue",lambda *args:None)
    monkeypatch.setattr(p.queue,"start",lambda:None)
    return calls

def data():
    return {"id":"a"*32,"preset":"Clip local","brief":"Un film de philosophie",
            "strategy":"Express","duration":20,"consent":True,"revision":""}

def test_mobile_submit_http(setup):
    secret=share.new_token();srv=server.server("127.0.0.1",0,secret)
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    base=f"http://127.0.0.1:{srv.server_port}"
    def call(route,x=None,auth=True):
        req=Request(base+route,data=json.dumps(x).encode() if x is not None else None,
                    headers={"Authorization":"Bearer "+secret} if auth else {})
        with urlopen(req,timeout=5) as res:return json.loads(res.read())
    try:
        with pytest.raises(HTTPError) as err:call("/api/missions",data(),False)
        assert err.value.code==401
        assert call("/api/options")["presets"]==["Clip local"]
        assert call("/api/estimate",data())["plans"]==2
        assert not setup
        row=call("/api/missions",data())
        assert row["state"]=="queued" and len(setup)==1
        assert call("/api/missions",data())["id"]==row["id"] and len(setup)==1
        assert call("/api/missions")[0]["production"]=="prepare"
        with pytest.raises(HTTPError):call("/api/missions",{**data(),"brief":"different"})
        assert len(setup)==1
    finally:srv.shutdown();srv.server_close();th.join(timeout=5)

def test_refuse_uncertain(setup,monkeypatch):
    calls=[]
    def fail(*args):calls.append(1);raise OSError("interruption")
    monkeypatch.setattr(p.creative,"create",fail)
    assert p.submit(data())["state"]=="uncertain"
    assert p.submit(data())["state"]=="uncertain"
    assert len(calls)==1

def test_revision(setup,monkeypatch):
    monkeypatch.setattr(p.review,"media",lambda k:({"state":"changes","kind":"creative","mission":"b"*32},None))
    monkeypatch.setattr(p.creative,"read",lambda k:{"state":"prepare","brief":"Original","stages":{}})
    p.submit({**data(),"revision":"c"*32,"brief":"Corriger la fin"})
    assert "Original" in setup[0][0] and "Corriger la fin" in setup[0][0]

def test_cloudflare_guard(tmp_path,monkeypatch):
    monkeypatch.setattr(cf.c,"OUT",tmp_path/"out")
    monkeypatch.delenv("EBOULE_CF_FREE_CONFIRMED_UTC",raising=False)
    with pytest.raises(ValueError):cf.image("test",True)
    assert cf.status()["tentatives"]==0
    monkeypatch.setenv("EBOULE_CF_FREE_CONFIRMED_UTC",cf.day())
    monkeypatch.setenv("EBOULE_CF_ACCOUNT","a"*32)
    monkeypatch.setenv("EBOULE_CF_TOKEN","b"*40)
    calls=[]
    buf=io.BytesIO();Image.new("RGB",(16,16)).save(buf,format="PNG")
    from types import SimpleNamespace
    class Response(io.BytesIO):
        headers=SimpleNamespace(get_content_type=lambda:"image/png")
    def open_req(req,timeout):
        calls.append(req.full_url)
        return Response(buf.getvalue())
    monkeypatch.setattr(cf,"build_opener",lambda *a:SimpleNamespace(open=open_req))
    with pytest.raises(ValueError):cf.image("test",False)
    for _ in range(3):assert Path(cf.image("test",True)).is_file()
    with pytest.raises(ValueError):cf.image("test",True)
    assert len(calls)==3 and all(x.startswith("https://api.cloudflare.com/") for x in calls)

def test_cloudflare_failure(tmp_path,monkeypatch):
    monkeypatch.setattr(cf.c,"OUT",tmp_path/"out")
    monkeypatch.setattr(cf,"config",lambda:("a"*32,"b"*40))
    from types import SimpleNamespace
    calls=[]
    def fail(*a,**k):calls.append(1);raise OSError("network")
    monkeypatch.setattr(cf,"build_opener",lambda *a:SimpleNamespace(open=fail))
    with pytest.raises(ValueError):cf.image("test",True)
    assert cf.status()["bloque"]
    with pytest.raises(ValueError):cf.image("test",True)
    assert len(calls)==1


def test_quality_preset_and_replay(setup,monkeypatch):
    import os
    config=Path(os.environ["EBOULE_MOBILE_PRESETS"])
    x=json.loads(config.read_text())
    x["Clip local"].update(video="animation",critic_model="vision-local",auto_repair=True)
    config.write_text(json.dumps(x))
    assert p.options()["quality"]["Clip local"]=={"review":True,"max_corrections":2}
    row=p.submit(data())
    assert row["state"]=="queued"
    assert setup[0][-2:]==("vision-local",True)
    config.unlink()
    assert p.submit(data())["id"]==row["id"] and len(setup)==1

def test_invalid_quality_preset(setup):
    import os
    config=Path(os.environ["EBOULE_MOBILE_PRESETS"])
    x=json.loads(config.read_text())
    x["Clip local"]["auto_repair"]=True
    config.write_text(json.dumps(x))
    with pytest.raises(ValueError):p.options()
    assert not setup
