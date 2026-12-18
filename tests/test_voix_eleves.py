import io
import json
import sys
import wave
from pathlib import Path
from zipfile import ZipFile
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import voix_eleves as v
import casting_heritage as cast

def pack(path, corrupt=False, unexpected=False):
    wav=io.BytesIO()
    with wave.open(wav,"wb") as w:
        w.setparams((1,2,24000,0,"NONE",""))
        w.writeframes(b"\x00\x08\x00\xf8"*12000)
    audio=wav.getvalue()
    profiles=[]
    with ZipFile(path,"w") as z:
        for i in range(2):
            original=b"fixture-generated-not-human-"+str(i).encode()
            key="VE-"+v.digest(original)[:16]
            profiles.append({"id":key,"nom":f"Voix test {i}","original_sha256":v.digest(original),
                "wav_sha256":"0"*64 if corrupt and i==1 else v.digest(audio),
                "autorisation":True,"categorie":"Fille"})
            z.writestr(key+"/original.mp4",original);z.writestr(key+"/enregistrement.wav",audio)
        if unexpected:z.writestr("../unexpected",b"x")
        z.writestr("manifest.json",json.dumps({"schema":1,"profiles":profiles,"casting":{"titre":"Test","roles":{"Élève A":[{"id":"VOIX_001","scene":"Accueil","texte":"Bonjour."}],"Élève B":[]}}}))
    return [row["id"] for row in profiles]

def test_private_import_and_rename(tmp_path,monkeypatch):
    monkeypatch.setattr(v.voix_privee.c,"OUT",tmp_path/"out")
    p=tmp_path/"pack.zip"; k,_=pack(p)
    v.import_pack(p)
    assert len(v.catalogue())==2
    rec,a=v.read(k)
    assert rec["categorie"]=="Non renseigné" and rec["autorisation"] is False
    assert a==Path(v.preview(k)) and a.is_file()
    assert not a.is_relative_to(tmp_path/"out")
    assert k not in dict((i,n) for n,i in cast.choices())
    v.rename(k,"Élève A","Garçon")
    v.import_pack(p)
    assert v.read(k)[0]["nom"]=="Élève A"
    assert v.read(k)[0]["categorie"]=="Garçon"

def test_guardian_authorization_and_revocation(tmp_path,monkeypatch):
    monkeypatch.setattr(v.voix_privee.c,"OUT",tmp_path/"out")
    p=tmp_path/"pack.zip"; k,_=pack(p);v.import_pack(p)
    with pytest.raises(ValueError):v.export_original(k)
    with pytest.raises(ValueError):v.authorize(k,"test reference",False)
    v.authorize(k,"test reference",True)
    assert v.export_original(k)==v.preview(k)
    assert k not in [i for _,i in cast.choices()]
    with pytest.raises(ValueError):cast.speak(k,"Bonjour",True)
    v.revoke(k,True)
    with pytest.raises(ValueError):v.export_original(k)
    assert Path(v.preview(k)).exists()

@pytest.mark.parametrize("corrupt,unexpected",[(True,False),(False,True)])
def test_reject_invalid_pack_without_partial_import(tmp_path,monkeypatch,corrupt,unexpected):
    monkeypatch.setattr(v.voix_privee.c,"OUT",tmp_path/"out")
    p=tmp_path/"pack.zip";pack(p,corrupt,unexpected)
    with pytest.raises(ValueError): v.import_pack(p)
    assert not v.catalogue()

def test_segment_and_casting(tmp_path,monkeypatch):
    monkeypatch.setattr(v.voix_privee.c,"OUT",tmp_path/"out")
    p=tmp_path/"pack.zip"; k,k2=pack(p);v.import_pack(p)
    assert v.roles(k)==[v.UNASSIGNED,"Élève A","Élève B"]
    assert len(v.segments(k))>=1
    v.assign(k,"Élève A")
    with pytest.raises(ValueError):v.assign(k2,"Élève A")
    sid=v.segments(k)[0]["id"]
    with pytest.raises(ValueError):v.save_segment(k,sid,"Réponse","Parole / réponse",0,.5,"Bonjour.","VOIX_001",False)
    v.save_segment(k,sid,"Réponse","Parole / réponse",0,.5,"Bonjour.","VOIX_001",True)
    assert v.segment(k,sid)["replique"]=="VOIX_001"
    with wave.open(v.preview_segment(k,sid),"rb") as w:assert w.getnframes()==12000
    with pytest.raises(ValueError):v.export_segment(k,sid)
    v.authorize(k,"test consent",True);assert Path(v.export_segment(k,sid)).exists()
    v.assign(k,"Élève B");assert not v.segment(k,sid)["replique"]
    v.import_pack(p);assert v.read(k)[0]["personnage"]=="Élève B"
