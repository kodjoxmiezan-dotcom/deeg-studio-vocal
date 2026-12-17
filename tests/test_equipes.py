import sys
import threading
from pathlib import Path
from urllib.error import HTTPError
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import equipes as e
import serveur_equipes as api
import projets_montage as p
import regie

def test_team_roundtrip(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    pic=tmp_path/"scene.png";Image.new("RGB",(16,16),"blue").save(pic)
    version=p.save("Film",None,[pic],None,None,None,regie.sync([pic],4),
        dict(default=4,ratio="Paysage 16:9",vg=100,mg=18,cg=100))
    a=e.add_member("Alice","editeur")
    b=e.add_member("Bob","editeur")
    r=e.add_member("Lecteur","lecteur")
    ws=e.create_workspace("Film commun")
    assert all("jeton" not in x and "token_hash" not in x for x in e.members())
    srv=api.server("127.0.0.1",0)
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    base=f"http://127.0.0.1:{srv.server_port}"
    try:
        assert api.catalogue(base,r["jeton"])[0]["id"]==ws
        with pytest.raises(HTTPError) as err:
            api.publish(base,r["jeton"],ws,None,version,True)
        assert err.value.code==403
        first=api.publish(base,a["jeton"],ws,None,version,True)
        second=api.publish(base,b["jeton"],ws,first["id"],version,True)
        with pytest.raises(e.Conflict) as err:
            api.publish(base,a["jeton"],ws,first["id"],version,True)
        assert err.value.head==second["id"]
        hist=api.history(base,r["jeton"],ws)
        assert hist["workspace"]["head"]==second["id"]
        assert len(hist["revisions"])==2
        imported=api.receive(base,r["jeton"],ws,first["id"],True)
        assert imported!=version
        assert p.digest(p.load(imported)[1][0])==p.digest(pic)
        e.revoke_member(r["id"])
        with pytest.raises(HTTPError) as err:
            api.catalogue(base,r["jeton"])
        assert err.value.code==401
        assert p.load(version)
    finally:
        srv.shutdown();srv.server_close();thread.join(timeout=5)

def test_tls_required():
    with pytest.raises(ValueError,match="HTTPS"):
        api.server("0.0.0.0",0)
