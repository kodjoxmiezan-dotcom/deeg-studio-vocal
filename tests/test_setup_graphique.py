import sys
from pathlib import Path
import hashlib
import json
from zipfile import ZipFile
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"clients/installateur"))
import protection_studio as auth
import setup_graphique as setup
import pack_payload as pack

def test_password(tmp_path):
    p=tmp_path/"auth.json"
    auth.write_password(p,"mon-secret-test-unique")
    assert auth.verify(p,"mon-secret-test-unique")
    assert not auth.verify(p,"mon-secret-incorrect")
    assert "mon-secret-test-unique" not in p.read_text()
    with pytest.raises(FileExistsError):auth.write_password(p,"nouveau-secret-test")
    assert not auth.verify(tmp_path/"absent","mon-secret-test-unique")

def test_payload_without_cmd(tmp_path,monkeypatch):
    archive=tmp_path/"payload.zip"
    manifest=pack.build(archive,legacy=False)
    assert "scripts/protection_studio.py" in manifest
    assert not any(k.lower().endswith(".cmd") for k in manifest)
    dest=tmp_path/"studio";setup.install(archive,dest)
    monkeypatch.setattr(setup,"payload",lambda:archive)
    setup.state(dest,"socle_verifie_moteurs_restants")
    state=json.loads((dest/setup.MARKER).read_text())
    assert state["remaining"] and state["payload_sha256"]==setup.digest(archive)
    assert state["status"]!="installation_achevee"

def test_download_integrity(tmp_path,monkeypatch):
    from io import BytesIO
    class Response(BytesIO):
        def geturl(self):return "https://example.invalid/file.zip"
    raw=b"trusted fixture"
    monkeypatch.setattr(setup,"DOWNLOADS",{"fixture":("https://example.invalid/file.zip",hashlib.sha256(raw).hexdigest(),len(raw))})
    calls=[]
    def open_url(*a,**k):calls.append(1);return Response(raw)
    monkeypatch.setattr(setup.urllib.request,"urlopen",open_url)
    assert setup.download("fixture",tmp_path,lambda msg:None).read_bytes()==raw
    setup.download("fixture",tmp_path,lambda msg:None)
    assert len(calls)==1
    (tmp_path/"fixture.zip").write_bytes(b"bad")
    monkeypatch.setattr(setup.urllib.request,"urlopen",lambda *a,**k:Response(b"x"*len(raw)))
    with pytest.raises(ValueError):setup.download("fixture",tmp_path,lambda msg:None)
    assert not (tmp_path/"fixture.part").exists()

def test_extract_exact_name(tmp_path):
    archive=tmp_path/"test.zip"
    with ZipFile(archive,"w") as z:z.writestr("../../bin/ffmpeg.exe",b"fixture")
    target=tmp_path/"safe"/"ffmpeg.exe"
    setup.extract_exe(archive,"ffmpeg.exe",target)
    assert target.read_bytes()==b"fixture"
    assert not (tmp_path/"bin").exists()
