from pathlib import Path
import sys
import threading
from urllib.error import HTTPError
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import collaboration as c
import projets_montage as p
import regie

def setup_project(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    pic=tmp_path/"image.png"
    Image.new("RGB",(16,16),"red").save(pic)
    key=p.save("Film",None,[pic],None,None,None,regie.sync([pic],4),
        dict(default=4,ratio="Paysage 16:9",vg=100,mg=18,cg=100))
    return key,pic

def test_share(tmp_path,monkeypatch):
    key,pic=setup_project(tmp_path,monkeypatch)
    with pytest.raises(ValueError):
        c.publish(key,False)
    meta=c.publish(key,True)
    secret=c.new_token()
    srv=c.server("127.0.0.1",0,secret)
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    base=f"http://127.0.0.1:{srv.server_port}"
    try:
        with pytest.raises(HTTPError) as err:
            c.remote_catalogue(base,c.new_token())
        assert err.value.code==401
        assert c.remote_catalogue(base,secret)[0]["id"]==meta["id"]
        with pytest.raises(ValueError):
            c.receive(base,secret,meta["id"],False)
        new=c.receive(base,secret,meta["id"],True)
        assert new!=key and p.digest(p.load(new)[1][0])==p.digest(pic)
        with pytest.raises(ValueError):
            c.revoke(meta["id"],False)
        c.revoke(meta["id"],True)
        assert not c.remote_catalogue(base,secret)
        assert p.load(new)
    finally:
        srv.shutdown();srv.server_close();th.join(timeout=5)

def test_private_and_tls(tmp_path,monkeypatch):
    key,pic=setup_project(tmp_path,monkeypatch)
    private=p.c.OUT.parent/".voix-privees"
    private.mkdir()
    # A real WAV reference selected in a montage must not be published.
    wav=private/"ref.wav"
    p.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",str(wav)])
    key=p.save("Privé",None,[pic],wav,None,None,regie.sync([pic],4),
        dict(default=4,ratio="Paysage 16:9",vg=100,mg=18,cg=100))
    with pytest.raises(ValueError,match="privée"):
        c.publish(key,True)
    with pytest.raises(ValueError,match="HTTPS"):
        c.server("0.0.0.0",0,c.new_token())
    with pytest.raises(ValueError):
        c.remote_catalogue("http://192.168.1.10:7862",c.new_token())


def test_https(tmp_path,monkeypatch):
    import subprocess
    import shutil
    import ssl
    from urllib.error import URLError
    if not shutil.which("openssl"):
        pytest.skip("OpenSSL absent")
    key,_=setup_project(tmp_path,monkeypatch)
    meta=c.publish(key,True)
    cert=tmp_path/"cert.pem";private=tmp_path/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
        "-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1",
        "-keyout",str(private),"-out",str(cert)],check=True,capture_output=True)
    secret=c.new_token()
    srv=c.server("127.0.0.1",0,secret,str(cert),str(private))
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    base=f"https://127.0.0.1:{srv.server_port}"
    try:
        with pytest.raises(URLError):
            c.remote_catalogue(base,secret)
        assert c.remote_catalogue(base,secret,str(cert))[0]["id"]==meta["id"]
        assert c.receive(base,secret,meta["id"],True,str(cert))!=key
    finally:
        srv.shutdown();srv.server_close();th.join(timeout=5)
