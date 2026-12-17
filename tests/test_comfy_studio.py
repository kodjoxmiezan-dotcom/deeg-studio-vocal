import io
import json
from pathlib import Path
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import comfy_studio as c

def test_profile(tmp_path,monkeypatch):
    monkeypatch.setattr(c.c,"OUT",tmp_path/"out")
    name=c.install_ace()
    assert c.install_ace()==name
    x=c.profile(name)
    assert len(x["bindings"]["duration"])==2
    assert len(x["bindings"]["seed"])==2
    with pytest.raises(ValueError):
        c.profile("../secret")
    with pytest.raises(ValueError):
        c.submit(name,"Local","style","",42,30,False)

def test_http_roundtrip(tmp_path,monkeypatch):
    monkeypatch.setattr(c.c,"OUT",tmp_path/"out")
    c.write_json(c.root()/"profils"/"image.json",dict(kind="image",
        graph={"1":{"class_type":"Test","inputs":{"text":""}}},
        bindings={"prompt":["1","text"]}))
    buf=io.BytesIO()
    Image.new("RGB",(16,16),"blue").save(buf,format="PNG")
    class Mock(BaseHTTPRequestHandler):
        count=0
        def log_message(self,*args):pass
        def send_data(self,body,kind="application/json"):
            self.send_response(200)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_POST(self):
            Mock.count+=1
            data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert data["prompt"]["1"]["inputs"]["text"]=="lagune"
            self.send_data(b'{"prompt_id":"abc"}')
        def do_GET(self):
            if self.path.startswith("/view?"):
                self.send_data(buf.getvalue(),"image/png")
            else:
                self.send_data(json.dumps({"abc":{"status":{"completed":True},
                  "outputs":{"1":{"images":[{"filename":"test.png","type":"output","subfolder":""}]}}}}).encode())
    srv=HTTPServer(("127.0.0.1",0),Mock)
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    monkeypatch.setattr(c,"endpoint",lambda mode:(f"http://127.0.0.1:{srv.server_port}",""))
    try:
        key=c.submit("image","Local","lagune","",42,30,True)
        assert key in c.jobs()
        status,files=c.collect(key,True)
        assert len(files)==1 and Path(files[0]).is_file()
        assert c.collect(key,True)[1]==files
        assert Mock.count==1
        assert c.c.catalogue("Images")
    finally:
        srv.shutdown();srv.server_close();th.join(timeout=5)

def test_ref_and_transport(monkeypatch):
    assert c.file_ref({"filename":"../secret.png"},"image") is None
    assert c.file_ref({"filename":"good.png","subfolder":"../private"},"image") is None
    monkeypatch.setenv("EBOULE_COMFY_URL","http://example.com")
    monkeypatch.setenv("EBOULE_COMFY_TOKEN","secret")
    with pytest.raises(ValueError):
        c.endpoint("Serveur privé")
