import sys
import json
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import directeur_pedagogique as dr
import studio_pedagogique as p
import dossier_pedagogique as d

def test_direction(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    course=tmp_path/"cours.txt";course.write_text("La conscience permet de se rapporter à soi-même.",encoding="utf8")
    model=tmp_path/"modele.txt";model.write_text("Compétence\nDéroulement",encoding="utf8")
    key=p.create("Conscience","Philosophie","Terminale",course,model,True)["id"]
    annex=tmp_path/"annexe.txt";annex.write_text("Situation de réflexion en binômes.",encoding="utf8")
    batch=d.add(key,[annex],d.ROLES[0],"Exemple d'activité",True)
    monkeypatch.setattr(p.planner,"models",lambda:["local"])
    phase={"titre":"Découverte","question_enseignant":"Que signifie se connaître ?","reponse_attendue":"Se rapporter à soi-même.","erreur_possible":"Connaître les autres.","relance_enseignant":"Qui est le sujet ?","action_eleves":"Discuter en binômes.","trace_ecrite":course.read_text(encoding="utf8"),"exercice":"Donne un exemple.","corrige":"Je réfléchis à mes décisions.","extrait_cours":course.read_text(encoding="utf8")}
    fiche={"rubriques":[{"rubrique":"Compétence","contenu":"Définir la conscience."},{"rubrique":"Déroulement","contenu":"Questionnement."}],"phases":[phase,dict(phase,titre="Application")]}
    evidence={"rubriques":[{"rubrique":"Compétence","extrait_modele":"Compétence"},{"rubrique":"Déroulement","extrait_modele":"Déroulement"}]}
    calls=[]
    def ask(m,s,i,payload):
        calls.append(payload)
        return evidence if s==p.STRUCT else fiche
    monkeypatch.setattr(p,"ask",ask)
    with pytest.raises(ValueError):dr.create(key,"local","Une mission",[],False)
    job=dr.create(key,"local","Une mission",[batch+"/1"],True)
    with pytest.raises(ValueError):dr.draft(key,job,"Compétence",True)
    rubrics,_=dr.analyze(key,job)
    raw=dr.draft(key,job,rubrics,True)
    assert calls[-1]["contexte_complementaire"]["documentation"][0]["texte"]==annex.read_text()
    assert p.read(key)["content"]["cours"]==course.read_text()
    with pytest.raises(ValueError):dr.approve(key,job,raw,False)
    dr.approve(key,job,raw,True)
    common={"feedback":"Relis la notion.","extrait_cours":course.read_text()}
    quiz=json.dumps({"exercices":[dict(common,type="vrai_faux",question=q,options=["Vrai","Faux"],correct=0) for q in ("Est-ce un rapport à soi ?","Est-ce une activité psychique ?")]})
    extra=json.dumps({"exercices":[dict(common,type="reflexion",question=q,elements=["Explique ton idée."],solutions=["Corrigé indicatif."]) for q in ("Réfléchis au rapport à soi.","Donne un exemple.")]})
    count=[]
    monkeypatch.setattr(dr.docs,"documents",lambda *args: count.append(1) or ["word.docx","pdf.pdf"])
    monkeypatch.setattr(dr.ex,"generate",lambda *args:quiz)
    def fail(*args):raise RuntimeError("Moteur interrompu")
    monkeypatch.setattr(dr.extra,"generate",fail)
    with pytest.raises(RuntimeError):dr.prepare(key,job,"Enseignante","",125,8,2,True)
    assert dr.read(key,job)["state"]=="preparation"
    monkeypatch.setattr(dr.extra,"generate",lambda *args:extra)
    x=dr.prepare(key,job,"Enseignante","",125,8,2,True)
    assert len(count)==1 and x["state"]=="livrables_a_valider"
    with pytest.raises(ValueError):dr.finalize(key,job,quiz,extra,False)
    x=dr.finalize(key,job,quiz,extra,True)
    assert x["state"]=="preproduction_validee" and Path(x["story_path"]).is_file()
    assert dr.ex.load(key,x["bank"]) and dr.extra.load(key,x["extra_bank"])
    r=p.read(key);r["title"]="Autre titre";p.write(r)
    with pytest.raises(ValueError):dr.verify_project(dr.read(key,job))
