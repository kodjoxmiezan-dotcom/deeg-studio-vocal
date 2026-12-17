"""Recette Windows du socle et de la protection HTTP, exécutée uniquement en CI."""
import http.cookiejar
import os
import secrets
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener,HTTPCookieProcessor,ProxyHandler,Request
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"clients/installateur")]
import setup_graphique as s

def main():
    root=Path(os.environ["RUNNER_TEMP"])/"eboule-install-test"
    password=secrets.token_urlsafe(24)
    s.provision(root,password,print)
    assert "socle_verifie_moteurs_restants" in (root/s.MARKER).read_text(encoding="utf8")
    proc,port=s.launch(root)
    base=f"http://127.0.0.1:{port}"
    client=build_opener(ProxyHandler({}),HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        deadline=time.monotonic()+120
        while True:
            if proc.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Démarrage non confirmé.")
            try:
                with client.open(base+"/config",timeout=2) as res:raise AssertionError("Config non protégée")
            except HTTPError as e:
                if e.code==401:break
                raise
            except (ConnectionError,OSError):time.sleep(1)
        def login(secret):
            data=urlencode({"username":"studio","password":secret}).encode()
            return client.open(Request(base+"/login",data=data,headers={"Content-Type":"application/x-www-form-urlencoded"}),timeout=10)
        try:
            with login("incorrect-test-password"):raise AssertionError("Mot de passe incorrect accepté.")
        except HTTPError as e:assert e.code in (400,401,403)
        with login(password) as res:assert res.status==200
        with client.open(base+"/config",timeout=10) as res:assert res.status==200
        print("Socle vérifié et contrôle d'accès testé. Moteurs neuronaux non installés.")
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(timeout=30)
if __name__=="__main__":main()
