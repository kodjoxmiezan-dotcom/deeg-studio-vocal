import io
import json
import sys
import wave
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import ace_music_local as ace
import chant_personnel as p
import missions_creatives as m

def make_wav(path,seconds=1):
    m.m.run(["ffmpeg","-v","error","-f","lavfi","-i",f"sine=frequency=440:duration={seconds}",
             "-ar","44100","-ac","1","-c:a","pcm_s16le",str(path)])
    return path

def test_ace_http_contract(tmp_path,monkeypatch):
    import threading
    from http.server import BaseHTTPRequestHandler,HTTPServer
    monkeypatch.setattr(ace.c,"OUT",tmp_path/"out")
    song=make_wav(tmp_path/"song.wav",5)
    key="a"*32
    submitted=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send_data(self,data,kind="application/json"):
            self.send_response(200)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_POST(self):
            assert self.path=="/api/sessions"
            submitted.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_data(json.dumps({"id":key}).encode())
        def do_GET(self):
            if self.path.endswith("/wav"):
                self.send_data(song.read_bytes(),"audio/wav")
            else:
                values={"/api/identity":{"service":"acemusic","version":"test"},
                        "/api/info":{"readiness":"ready"},
                        "/api/sessions/"+key:{"status":"complete"}}
                self.send_data(json.dumps(values[self.path]).encode())
    srv=HTTPServer(("127.0.0.1",0),Handler)
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    monkeypatch.setattr(ace,"BASE",f"http://127.0.0.1:{srv.server_port}")
    try:
        assert ace.submit("Zouglou","École",5,42)==key
        assert submitted[0]["lyrics"]=="École" and submitted[0]["batch"]==1
        assert p.duration(ace.collect(key))==pytest.approx(5)
        with pytest.raises(ValueError):
            ace.collect("../secret")
    finally:
        srv.shutdown();srv.server_close();th.join(timeout=5)

def test_ace_resume(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    song=make_wav(tmp_path/"song.wav",5)
    rec={"id":"a"*32,"jobs":{}}
    calls=[]
    monkeypatch.setattr(ace,"submit",lambda *args:calls.append(args) or "a"*32)
    monkeypatch.setattr(ace,"collect",lambda key:str(song))
    a=m.generate_ace(rec,"style","lyrics",5)
    b=m.generate_ace(m.read(rec["id"]),"style","lyrics",5)
    assert a==b and len(calls)==1

def test_remix_and_reference(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    vocal=make_wav(tmp_path/"voice.wav",2)
    instrumental=make_wav(tmp_path/"instrumental.wav",2)
    result=p.remix(vocal,instrumental,2)
    assert p.duration(result)==pytest.approx(2)
    with pytest.raises(ValueError,match="désalignée"):
        p.remix(vocal,instrumental,5)
    monkeypatch.setattr(p.v,"preferred",lambda:vocal)
    with pytest.raises(ValueError,match="changé"):
        p.convert(vocal,"wrong")


def test_lyrics_review():
    import controle_paroles as r
    assert r.compare("[Couplet]\nBonjour à tous !","bonjour à tous")["wer_indicatif"]==0
    assert r.compare("un deux trois","un trois")["distance"]==1
    assert r.compare("un","un deux trois")["wer_indicatif"]==2
    with pytest.raises(ValueError):
        r.compare("[Refrain]","bonjour")
