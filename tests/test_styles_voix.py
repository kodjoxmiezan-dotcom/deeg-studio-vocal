import io
import json
import hashlib
import wave
from pathlib import Path
from zipfile import ZipFile
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import styles_voix as s
import voix_privee as v
import casting_heritage as cast

def make_wav():
    data=io.BytesIO()
    with wave.open(data,"wb") as w:
        w.setparams((1,2,24000,0,"NONE",""))
        w.writeframes(b"\x00\x08"*240000)
    return data.getvalue()

def test_private_pack(tmp_path,monkeypatch):
    monkeypatch.setattr(s.c,"OUT",tmp_path/"out")
    ref=make_wav()
    original=b"test-original"
    rows=[]
    pack=tmp_path/"styles.zip"
    with ZipFile(pack,"w") as z:
        for style in s.STYLES:
            src=original+style.encode()
            z.writestr(style+".m4a",src)
            z.writestr(style+".wav",ref)
            rows.append({"style":style,"original":style+".m4a","reference":style+".wav",
                         "original_sha256":s.digest(src),"reference_sha256":s.digest(ref)})
        z.writestr("manifest.json",json.dumps({"schema":1,"profiles":rows}))
    with pytest.raises(ValueError):
        s.import_pack(pack,False)
    s.import_pack(pack,True)
    s.import_pack(pack,True)
    assert v.preferred().read_bytes()==ref
    assert v.preferred("animation")!=v.preferred()
    assert len(s.available())==2
    assert ("Éboulé Miezan — animateur de jeu","personnelle-animation") in cast.choices()
    assert not v.preferred().is_relative_to(s.c.OUT)
    v.revoke()
    assert s.available()==[]
