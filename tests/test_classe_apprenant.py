import json
import sys
from pathlib import Path
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import studio_pedagogique as p
import bibliotheque_classes as b
import parcours_apprenant as learn
import scenarisation_pedagogique as s
import exercices_pedagogiques as ex
import capsule_pedagogique as cap
from test_scenarisation_pedagogique import project

def test_room_and_cast(project,tmp_path,monkeypatch):
    key,course=project
    image=tmp_path/"room.jpg";Image.new("RGB",(640,480),"green").save(image)
    with pytest.raises(ValueError):b.register("Classe","Tableau", [image],["Vue générale"],False)
    room=b.register("Classe","Tableau et tables", [image],["Vue générale"],True)
    assert b.choices()==[("Classe",room)]
    template=tmp_path/"modele.txt"
    new=p.create("Suite","Philosophie","Terminale",course,template,True)
    assert any(r["role"]=="salle_classe" for r in b.add_to_project(new["id"],room))
    with pytest.raises(ValueError):b.add_to_project(new["id"],room)
    _,story=s.validate(key,s.prepare(key,"Enseignante","",125,8,True),True)
    portraits={}
    for name,color in (("t","red"),("a","blue"),("b","yellow")):
        dest=tmp_path/(name+".png");Image.new("RGB",(64,64),color).save(dest);portraits[name]=dest
    monkeypatch.setattr(b.persons,"load",lambda k:{"character":{"t":"prof-f","a":"eleve-g","b":"eleve-f"}[k]})
    monkeypatch.setattr(b.persons,"resolve",lambda k,o:portraits[k])
    plan=b.cast_plan(key,story,room,["t","a","b"],["ville","scolaire-g","scolaire-f"],True)
    assert len(plan["cast"])==3 and len(plan["shots"])==24
    assert all(v["angle_reference"]=="Vue générale" for v in plan["shots"])
    with pytest.raises(ValueError):b.cast_plan(key,story,room,["t","a","a"],["ville","scolaire-g","scolaire-f"],True)
    (b.room_folder(room)/"vue-1.png").write_bytes(b"changed")
    with pytest.raises(ValueError):b.load(room)

def test_learner(project,tmp_path,monkeypatch):
    key,course=project
    _,story=s.validate(key,s.prepare(key,"Enseignante","",125,8,True),True)
    quote=course.read_text(encoding="utf8")
    bank=ex.approve(key,json.dumps({"exercices":[{"type":"vrai_faux","question":q,"options":["Vrai","Faux"],"correct":0,"feedback":"Le cours le précise.","extrait_cours":quote} for q in ("Peut-on se rapporter à soi ?","La conscience concerne-t-elle soi-même ?")]}),True)
    film=tmp_path/"test.mp4"
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=160x90:r=25","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(film)])
    reports=[]
    for phase in (1,2):
        path=tmp_path/f"report-{phase}.json"
        path.write_text(json.dumps({"project":key,"fiche_sha256":s.fingerprint(p.read(key)),"storyboard_sha256":cap.pm.digest(story),"phase":phase,"state":"a_valider","output_sha256":cap.pm.digest(film),"seconds":1,"plans":[{"mode":"tableau_illustre"}]}),encoding="utf8")
        reports.append(path)
    with pytest.raises(ValueError):learn.publish(key,story,bank,[film]*2,reports,False)
    with pytest.raises(ValueError):learn.publish(key,story,bank,[film]*2,reports[::-1],True)
    rec=learn.publish(key,story,bank,[film]*2,reports,True)
    assert len(learn.choices(key))==1
    assert learn.video(key,rec["id"],1)[1]=="Support illustré inclus."
    st=learn.start(key,rec["id"]);st,res=ex.answer(st,"Vrai");assert res["correct"]
    r=p.read(key);r["approved"]["phases"][0]["trace_ecrite"]="Révision";p.write(r)
    with pytest.raises(ValueError):learn.load(key,rec["id"])
