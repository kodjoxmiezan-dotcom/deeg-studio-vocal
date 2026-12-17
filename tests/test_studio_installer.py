import importlib.util
import json
from pathlib import Path
from zipfile import ZipFile
import pytest

ROOT=Path(__file__).resolve().parents[1]/"clients/installateur"
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/(name+".py"))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def test_installer(tmp_path):
    pack=load("pack_payload");setup=load("setup_studio")
    archive=tmp_path/"payload.zip";manifest=pack.build(archive)
    assert "scripts/interface_studio.py" in manifest
    assert "scripts/voix_privee.py" in manifest
    assert "profils_vocaux/catalogue.json" in manifest
    assert not any(".voix-privees" in k or k.endswith((".wav",".m4a",".mp4")) for k in manifest)
    target=tmp_path/"studio"
    assert setup.install(archive,target)==target
    assert (target/"lancer_studio.cmd").is_file()
    marker=target/"private.txt";marker.write_text("preserve")
    with pytest.raises(ValueError):setup.install(archive,target)
    assert marker.read_text()=="preserve"

def test_corrupt_and_traversal(tmp_path):
    setup=load("setup_studio")
    archive=tmp_path/"bad.zip"
    with ZipFile(archive,"w") as z:
        z.writestr("scripts/interface_studio.py","invalid")
        z.writestr("INSTALL_MANIFEST.json",json.dumps({"scripts/interface_studio.py":"0"*64}))
    with pytest.raises(ValueError):setup.install(archive,tmp_path/"target")
    assert not (tmp_path/"target").exists()
    with ZipFile(archive,"w") as z:
        z.writestr("../bad","invalid")
        z.writestr("INSTALL_MANIFEST.json",json.dumps({"../bad":"0"*64}))
    with pytest.raises(ValueError):setup.install(archive,tmp_path/"target")
    assert not (tmp_path/"bad").exists()
