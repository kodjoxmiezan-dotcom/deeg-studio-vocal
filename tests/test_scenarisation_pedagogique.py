import sys
import json
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import studio_pedagogique as p
import scenarisation_pedagogique as s
import cinema_agents as cinema

@pytest.fixture
def project(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    course=tmp_path/"cours.txt";course.write_text("La conscience permet de se rapporter à soi-même.",encoding="utf8")
    template=tmp_path/"modele.txt";template.write_text("Compétence\nDéroulement",encoding="utf8")
    r=p.create("Conscience","Philosophie","Terminale",course,template,True)
    phase={"titre":"Découverte","question_enseignant":"Que signifie se connaître ?","reponse_attendue":"Se rapporter à soi-même.","erreur_possible":"Connaître les autres.","relance_enseignant":"Qui est le sujet de cette connaissance ?","action_eleves":"Discuter en binômes.","trace_ecrite":course.read_text(encoding="utf8"),"exercice":"Donnez un exemple.","corrige":"Je réfléchis à mes décisions.","extrait_cours":course.read_text(encoding="utf8")}
    fiche={"rubriques":[{"rubrique":"Compétence","contenu":"Définir la conscience."},{"rubrique":"Déroulement","contenu":"Questionnement."}],"phases":[phase,dict(phase,titre="Application")]}
    r.update(rubrics=["Compétence","Déroulement"],draft=fiche,state="fiche_a_valider")
    p.write(r)
    p.approve(r["id"],json.dumps(fiche),True)
    return r["id"],course

def test_storyboard(project,monkeypatch):
    key,_=project
    raw=s.prepare(key,"Enseignante","",125,8,True)
    x=json.loads(raw)
    assert len(x["shots"])==24
    assert [v["kind"] for v in x["shots"][:4]]==["parole","recherche","parole","parole"]
    assert x["shots"][1]["frames"]==200
    assert all(a["start_frame"]+a["frames"]==b["start_frame"] for a,b in zip(x["shots"],x["shots"][1:]))
    with pytest.raises(ValueError):s.validate(key,raw,False)
    x["shots"][0]["texte"]="Réplique altérée"
    with pytest.raises(ValueError):s.validate(key,json.dumps(x),True)
    x,path=s.validate(key,raw,True)
    lines=s.spoken_batch(key,path,1)
    assert len(lines)==7 and lines[0]["text"]=="Que signifie se connaître ?"
    assert lines[1]["speaker"]==1 and lines[3]["speaker"]==2
    calls=[]
    monkeypatch.setattr(cinema,"create_scripted",lambda *args:calls.append(args) or "cinema-id")
    assert s.cinema_batch(key,path,1,["a","b","c"],["a.png","b.png","c.png"],"profile",True)=="cinema-id"
    assert calls[0][4]==lines
    r=p.read(key);r["approved"]["phases"][0]["trace_ecrite"]="Texte modifié";p.write(r)
    with pytest.raises(ValueError):s.read_storyboard(key,path)

def test_reuse(project):
    key,course=project
    assert s.model_library()[0]["project"]==key
    r=s.reuse(key,"Autre leçon",course,True)
    assert r["id"]!=key and r["discipline"]=="Philosophie" and r["state"]=="sources_importees"
    assert r["content"]["modele"]=="Compétence\nDéroulement"

def test_scripted_no_rewrite(tmp_path,monkeypatch):
    monkeypatch.setattr(cinema.c,"OUT",tmp_path/"out")
    key="a"*32
    def create(*args):
        cinema.write({"id":key,"state":"prepare","stages":{},"jobs":{}})
        return key
    monkeypatch.setattr(cinema,"create",create)
    lines=[{"speaker":0,"text":"Question ?"},{"speaker":1,"text":"Réponse."}]
    assert cinema.create_scripted("test",["a","b"],["a.png","b.png"],"profile",lines,True)==key
    assert cinema.read(key)["scripted_lines"]==lines
    with pytest.raises(ValueError):cinema.create_scripted("test",["a","b"],[], "profile",[{"speaker":9,"text":"a"},lines[1]],True)
