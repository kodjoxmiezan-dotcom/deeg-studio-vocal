import sys, socket
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import mobile_runtime as runtime

def test_private_runtime():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    try:
        url, token, _ = runtime.start("local","",port,"","",True)
        assert url==f"http://127.0.0.1:{port}/"
        assert urlopen(url,timeout=5).status==200
        with pytest.raises(HTTPError) as error:
            urlopen(url+"api/options",timeout=5)
        assert error.value.code==401
        req=Request(url+"api/options",headers={"Authorization":"Bearer "+token})
        assert urlopen(req,timeout=5).status==200
        with pytest.raises(ValueError):runtime.start("local","",port,"","",True)
    finally:
        assert runtime.stop()[1]==""

def test_refuses_network_without_tls():
    with pytest.raises(ValueError):runtime.start("tls","0.0.0.0",7864,"","",True)
    with pytest.raises(ValueError):runtime.start("tls","192.168.0.5",7864,"","",True)
    with pytest.raises(ValueError):runtime.start("local","",7864,"","",False)
