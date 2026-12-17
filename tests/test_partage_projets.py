import json
from pathlib import Path
import sys
from zipfile import ZipFile
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import partage_projets as share
import projets_montage as p
import regie

def test_transfer(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"a"/"out")
    pic=tmp_path/"image.png"
    Image.new("RGB",(16,16),"red").save(pic)
    key=p.save("Film",None,[pic],None,None,None,regie.sync([pic],4),
               dict(default=4,ratio="Paysage 16:9",vg=100,mg=18,cg=100))
    archive=share.export_bundle(key)
    monkeypatch.setattr(p.c,"OUT",tmp_path/"b"/"out")
    new=share.import_bundle(archive)
    assert new!=key
    x,paths,audio,raw=p.load(new)
    assert x["title"]=="Import · Film"
    assert p.digest(paths[0])==p.digest(pic)
    assert json.loads(raw)["shots"][0]["length"]==100
    assert share.import_bundle(archive)!=new
    assert len(list(p.assets().iterdir()))==1
    broken=tmp_path/"bad.zip"
    with ZipFile(archive) as z,ZipFile(broken,"w") as out:
        for name in z.namelist():
            out.writestr(name,z.read(name) if name=="projet.json" else b"corrupted")
    with pytest.raises(ValueError,match="corrompu"):
        share.import_bundle(broken)
    with ZipFile(archive) as z,ZipFile(broken,"w") as out:
        for name in z.namelist():
            out.writestr(name,z.read(name))
        out.writestr("../escape.txt","bad")
    with pytest.raises(ValueError,match="inattendu"):
        share.import_bundle(broken)
