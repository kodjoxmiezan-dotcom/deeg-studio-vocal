import io
import json
from pathlib import Path
import sys
import threading
from http.client import HTTPConnection
from email.message import Message
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import hosted_mobile as h

SECRET="A"*43+"="
UPSTREAM="B"*43

def exercise(base="",upstream="",transport=h.relay):
    srv=h.server("127.0.0.1",0,SECRET,base,upstream,transport)
    thread=threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    return srv,thread

def call(srv,path,method="GET",token=None,body=None):
    conn=HTTPConnection("127.0.0.1",srv.server_port,timeout=5)
    headers={}
    if token:headers["Authorization"]="Bearer "+token
    if body is not None:headers["Content-Type"]="application/json"
    try:
        conn.request(method,path,body=body,headers=headers)
        r=conn.getresponse()
        return r.status,r.read(),dict(r.getheaders())
    finally:conn.close()

def close(srv,thread):
    srv.shutdown();srv.server_close();thread.join()

def test_gateway_unconfigured_and_shell():
    srv,thread=exercise()
    try:
        assert call(srv,"/healthz")[0]==200
        status,body,headers=call(srv,"/")
        assert status==200 and "ÉBOULÉ STUDIO".encode() in body
        assert headers["Cache-Control"]=="no-store"
        assert call(srv,"/manifest.webmanifest")[0]==200
        assert call(srv,"/api/options")[0]==401
        assert call(srv,"/api/options",token=SECRET)[0]==503
        assert call(srv,"/api/hosting",token=SECRET)[0]==200
        assert call(srv,"/api/missions","POST",SECRET,b'{}')[0]==503
        assert call(srv,"/api/missions","POST",SECRET,b'[]')[0]==400
        assert call(srv,"/.env",token=SECRET)[0]==404
        assert call(srv,"/api/options?url=https://evil.invalid",token=SECRET)[0]==404
        assert call(srv,"/api/reviews/../video",token=SECRET)[0]==404
    finally:close(srv,thread)

class MockResponse(io.BytesIO):
    status=200
    def __init__(self,data,mime):
        super().__init__(data)
        self.headers=Message()
        self.headers["Content-Type"]=mime
        self.headers["Content-Length"]=str(len(data))

def test_gateway_relay_credentials_and_methods():
    calls=[]
    def fake(base,secret,route,method,data):
        calls.append((base,secret,route,method,data))
        return MockResponse(b'{"ok":true}',"application/json")
    srv,thread=exercise("https://studio.example.org",UPSTREAM,fake)
    try:
        assert call(srv,"/api/missions","POST","wrong",b'{}')[0]==401
        assert not calls
        assert call(srv,"/api/missions","POST",SECRET,b'{}')[0]==200
        assert calls==[("https://studio.example.org",UPSTREAM,"/api/missions","POST",b'{}')]
        assert call(srv,"/api/proxy","POST",SECRET,b'{}')[0]==404
        assert len(calls)==1
    finally:close(srv,thread)

@pytest.mark.parametrize("bad",["http://studio.example.org","https://127.0.0.1",
    "https://studio.example.org/path","https://foo.local","https://user@studio.example.org","https://studio.example.org:444"])
def test_reject_bad_upstream(bad):
    with pytest.raises(ValueError):h.upstream_url(bad)

def test_startup_requires_separate_tokens():
    with pytest.raises(ValueError):h.server("127.0.0.1",0,"")
    with pytest.raises(ValueError):h.server("127.0.0.1",0,UPSTREAM,"https://studio.example.org",UPSTREAM)
    with pytest.raises(ValueError):h.server("127.0.0.1",0,SECRET,"https://studio.example.org")
