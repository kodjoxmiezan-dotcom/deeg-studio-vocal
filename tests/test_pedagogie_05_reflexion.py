import json
import sys
from pathlib import Path
from zipfile import ZipFile
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import activites_classe as a
import exercices_complementaires as extra
import export_lecon_reflexion as export
import parcours_apprenant as learn
import exercices_pedagogiques as ex
import scenarisation_pedagogique as s
import studio_pedagogique as p
from test_scenarisation_pedagogique import project

def test_activity_no_duplicate(project,tmp_path,monkeypatch):
    key,_=project
    _,story=s.validate(key,s.prepare(key,"Enseignante","",125,3,True),True)
    ref=tmp_path/"ref.png";Image.new("RGB",(64,64),"green").save(ref)
    profile=a.comfy.root()/"profils"/"classroom.json";profile.parent.mkdir(parents=True)
    profile.write_text("{}")
    monkeypatch.setattr(a,"profiles",lambda:["classroom"])
    monkeypatch.setattr(a.comfy,"validate_profile",lambda *args:{"compatible_noeuds":True})
    shot=next(v for v in s.read_storyboard(key,story)["shots"] if v["kind"]=="recherche")
    job=a.create(key,story,shot["id"],ref,"classroom",True)
    calls=[]
    monkeypatch.setattr(a.comfy,"submit",lambda *args:calls.append(args) or "task")
    monkeypatch.setattr(a.comfy,"collect",lambda *args:("En cours",[]))
    assert a.advance(key,job,True)[0]["state"]=="soumis"
    a.advance(key,job,True)
    assert len(calls)==1
    job2=a.create(key,story,shot["id"],ref,"classroom",True)
    def fail(*args):raise OSError("Interruption")
    monkeypatch.setattr(a.comfy,"submit",fail)
    with pytest.raises(OSError):a.advance(key,job2,True)
    with pytest.raises(ValueError,match="incertaine"):a.advance(key,job2,True)

def test_offline_export(project,tmp_path,monkeypatch):
    key,course=project
    quote=course.read_text(encoding="utf8")
    common={"feedback":"Relire le cours.","extrait_cours":quote}
    data={"exercices":[dict(common,type="appariement",question="Associer",elements=["A","B"],solutions=["1","2"]),dict(common,type="classement",question="Classer",elements=["B","A"],solutions=["A","B"]),dict(common,type="texte_a_completer",question="Compléter",elements=["La ___"],solutions=["conscience"]),dict(common,type="reflexion",question="Réfléchir",elements=["Expliquez."],solutions=["Corrigé indicatif."])]}
    raw=json.dumps(data)
    with pytest.raises(ValueError):extra.approve(key,raw,False)
    bank=extra.approve(key,raw,True)
    assert len(extra.load(key,bank))==4
    film=tmp_path/"video.mp4";film.write_bytes(b"synthetic fixture")
    asset=export.pm.store(film)
    monkeypatch.setattr(learn,"load",lambda *args:{"title":"Cours </script>","discipline":"Philosophie","level":"Terminale","bank":"base","phases":[{"title":"Phase 1","phase":1,"illustrated":True,"asset":asset}]})
    monkeypatch.setattr(ex,"load",lambda *args:{"exercices":[dict(common,type="vrai_faux",question="Question",options=["Vrai","Faux"],correct=0)]})
    with pytest.raises(ValueError):export.export(key,"release",bank,False)
    dest=export.export(key,"release",bank,True)
    with ZipFile(dest) as z:
        assert set(z.namelist())=={"index.html","LISEZ-MOI.txt","videos/phase-1.mp4"}
        html=z.read("index.html").decode()
        assert r"Cours \u003c/script\u003e" in html
        assert z.read("videos/phase-1.mp4")==film.read_bytes()
        assert "appariement" in html and "reflexion" in html
    data["exercices"][2]["solutions"]=["a","b"]
    with pytest.raises(ValueError):extra.check(data,quote)
