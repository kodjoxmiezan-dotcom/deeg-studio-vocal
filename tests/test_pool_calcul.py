import json
import sys
import threading
from pathlib import Path
from http.server import HTTPServer
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import pool_calcul as p
import worker_hybride as worker
import hybride

def test_parallel_real_http(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    model=tmp_path/"model";model.mkdir();(model/"model_index.json").write_text("{}")
    monkeypatch.setattr(p.c,"MODEL",model)
    monkeypatch.setattr(hybride,"devices",lambda:[{"device":"cuda:0","vram_gib":8}])
    token="x"*40;monkeypatch.setattr(worker,"TOKEN",token)
    barrier=threading.Barrier(2)
    calls=[]
    def image(prompt,seed,mode):
        calls.append(prompt)
        barrier.wait(timeout=5)
        return Image.new("RGB",(16,16),"red")
    monkeypatch.setattr(p.c,"generate_image",image)
    servers=[HTTPServer(("127.0.0.1",0),worker.Handler) for _ in range(2)]
    threads=[threading.Thread(target=s.serve_forever,daemon=True) for s in servers]
    for t in threads:t.start()
    config=tmp_path/"nodes.json"
    config.write_text(json.dumps([{"name":str(i),"url":f"http://127.0.0.1:{s.server_port}","token":token} for i,s in enumerate(servers)]))
    monkeypatch.setenv("EBOULE_POOL_CONFIG",str(config))
    try:
        with pytest.raises(ValueError):p.batch(["a","b"],42,False)
        rows=p.batch(["a","b"],42,True)
        assert len(rows)==2 and all(Path(r["file"]).is_file() for r in rows)
        assert set(calls)=={"a","b"}
        assert len({r["machine"] for r in rows})==2
        assert all(r["samples"]==1 and r["reservation"] is None for r in p.status(True))
        assert token not in str(p.status(True))
    finally:
        for s in servers:s.shutdown();s.server_close()
        for t in threads:t.join(timeout=5)

def test_uncertain(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    cfg=tmp_path/"nodes.json"
    cfg.write_text(json.dumps([{"name":"a","url":"http://127.0.0.1:7861","token":"x"*40}]))
    monkeypatch.setenv("EBOULE_POOL_CONFIG",str(cfg))
    monkeypatch.setattr(p.remote,"health",lambda *args:{"gpu":[{"device":"cuda:0"}],"image_modele_installe":True})
    calls=[]
    def fail(*args):
        calls.append(1);raise OSError("connection lost")
    monkeypatch.setattr(p.remote,"image",fail)
    assert "error" in p.batch(["a","b"],42,True)[0]
    assert len(calls)==1
    assert p.status(True)[0]["reservation"]=="uncertain"
    with pytest.raises(ValueError):p.batch(["a"],42,True)
    with pytest.raises(ValueError):p.release("a",False)
    p.release("a",True)
    assert p.status(True)[0]["ready"]

def test_duplicate_reservation(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    assert p.reserve("worker")
    assert not p.reserve("worker")
    p.finish("worker",False)
    assert not p.reserve("worker")
