from pathlib import Path
import sys
import threading
from http.server import HTTPServer
from urllib.error import HTTPError
import pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import hybride as h
import serveur_hybride as client
import worker_hybride as worker
import creation


def test_selection(monkeypatch):
    assert h.choose_device("Automatique local", []) == "cpu"
    assert h.choose_device("CPU local", [{"device":"cuda:0"}]) == "cpu"
    with pytest.raises(ValueError):
        h.choose_device("GPU local", [])
    assert h.choose_device("GPU local", [{"device":"cuda:0","vram_gib":4},
                                         {"device":"cuda:1","vram_gib":12}]) == "cuda:1"
    assert h.choose_device("Automatique local", [{"device":"mps"}]) == "mps"
    monkeypatch.setattr(h,"_encoder_test", lambda n: False)
    assert h.encoding("Automatique GPU")[0] == "libx264"
    monkeypatch.setattr(h,"_encoder_test", lambda n: n=="h264_qsv")
    assert h.encoding("Automatique GPU")[0] == "h264_qsv"


def test_remote_security(monkeypatch):
    monkeypatch.setenv("EBOULE_WORKER_URL","http://example.com")
    monkeypatch.setenv("EBOULE_WORKER_TOKEN","x"*40)
    with pytest.raises(ValueError):
        client.config()
    with pytest.raises(ValueError, match="Autorisez"):
        client.health(False)


def test_roundtrip(tmp_path, monkeypatch):
    token = "private-test-token-"+"x"*30
    monkeypatch.setattr(worker,"TOKEN",token)
    monkeypatch.setattr(h,"devices",lambda:[])
    monkeypatch.setattr(creation,"generate_image",
                        lambda prompt,seed,mode:Image.new("RGB",(16,16),"red"))
    monkeypatch.setattr(creation,"OUT",tmp_path)
    server=HTTPServer(("127.0.0.1",0),worker.Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("EBOULE_WORKER_URL",f"http://127.0.0.1:{server.server_port}")
        monkeypatch.setenv("EBOULE_WORKER_TOKEN",token)
        assert client.health(True)["protocol"]==1
        with pytest.raises(ValueError):
            creation.illustrer("lagune",42,"Serveur GPU distant",False)
        path=creation.illustrer("lagune",42,"Serveur GPU distant",True)
        with Image.open(path) as im:
            assert im.getpixel((0,0))==(255,0,0)
        monkeypatch.setenv("EBOULE_WORKER_TOKEN","wrong"*10)
        with pytest.raises(HTTPError) as err:
            client.health(True)
        assert err.value.code==401
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
