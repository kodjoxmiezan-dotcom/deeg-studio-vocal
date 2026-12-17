import io
import json
import sys
import threading
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import serveur_mobile as s
import collaboration as share

def test_pwa_assets():
    srv=s.server("127.0.0.1",0,share.new_token())
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    base=f"http://127.0.0.1:{srv.server_port}"
    try:
        with urlopen(base+"/manifest.webmanifest",timeout=5) as res:
            assert res.headers.get_content_type()=="application/manifest+json"
            data=json.load(res)
        assert data["display"]=="standalone" and data["scope"]=="/"
        for item in data["icons"]:
            with urlopen(base+item["src"],timeout=5) as res:
                im=Image.open(io.BytesIO(res.read()))
                n=int(item["sizes"].split("x")[0])
                assert im.size==(n,n)
        with urlopen(base+"/mobile-sw.js",timeout=5) as res:
            sw=res.read().decode()
            assert 'headers.has("Authorization")' in sw
            assert 'ASSETS.includes(u.pathname)' in sw
        with urlopen(base+"/",timeout=5) as res:
            assert "worker-src 'self'" in res.headers["Content-Security-Policy"]
            assert "manifest.webmanifest" in res.read().decode()
        for path in ("/api/missions","/api/reviews","/api/options"):
            with pytest.raises(HTTPError) as exc:urlopen(base+path,timeout=5)
            assert exc.value.code==401
    finally:srv.shutdown();srv.server_close();th.join(timeout=5)

def test_desktop_address():
    import importlib.util
    path=Path(__file__).resolve().parents[1]/"clients/desktop/studio_client.py"
    spec=importlib.util.spec_from_file_location("studio_desktop",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.normalize("https://studio.example:7864")=="https://studio.example:7864/"
    for value in ("http://studio.example","https://u:p@studio.example","https://studio.example/a","https://studio.example?token=x","https://studio.example:99999","https://studio.example\\evil"):
        with pytest.raises(ValueError):mod.normalize(value)
