import json
import sys
from pathlib import Path
from zipfile import ZipFile
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import studio_pedagogique as p

def test_active_workflow(tmp_path,monkeypatch):
    monkeypatch.setattr(p.c,"OUT",tmp_path/"out")
    course=tmp_path/"cours.txt";course.write_text("La conscience permet de se rapporter à soi-même.",encoding="utf8")
    template=tmp_path/"modele.docx"
    with ZipFile(template,"w") as z:
        z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Compétence</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Déroulement</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
    assert p.extract(template)=="Compétence\nDéroulement"
    with pytest.raises(ValueError):p.create("Conscience","Philosophie","Terminale",course,template,False)
    r=p.create("Conscience","Philosophie","Terminale",course,template,True)
    k=r["id"]
    rubric={"rubriques":[{"rubrique":"Compétence","extrait_modele":"Compétence"},{"rubrique":"Déroulement","extrait_modele":"Déroulement"}]}
    phase={"titre":"Découverte","question_enseignant":"Que signifie se connaître ?","reponse_attendue":"Se rapporter à soi-même.","erreur_possible":"Connaître tous les autres.","relance_enseignant":"Qui est le sujet de cette connaissance ?","action_eleves":"Discuter en binômes.","trace_ecrite":"La conscience permet de se rapporter à soi-même.","exercice":"Donnez un exemple.","corrige":"Je réfléchis à mes décisions.","extrait_cours":course.read_text(encoding="utf8")}
    fiche={"rubriques":[{"rubrique":"Compétence","contenu":"Définir la conscience."},{"rubrique":"Déroulement","contenu":"Questionnement et exercice."}],"phases":[phase,dict(phase,titre="Application")]}
    feedback={"explication":"Distinguez soi et autrui.","indice":"Qui réfléchit ?","exercice":"Donnez un autre exemple.","extrait_cours":course.read_text(encoding="utf8")}
    monkeypatch.setattr(p,"ask",lambda m,s,i,data:rubric if s==p.STRUCT else fiche if s==p.FICHE else feedback)
    names,_=p.analyze(k,"local")
    with pytest.raises(ValueError):p.draft(k,"local",names,False)
    raw=p.draft(k,"local",names,True)
    with pytest.raises(ValueError):p.tutor(k,"local","Que signifie la conscience ?")
    with pytest.raises(ValueError):p.approve(k,raw,False)
    rows=p.approve(k,raw,True)
    assert len(rows)==16 and rows[0]["action"]=="Pose une question"
    assert rows[2]["action"]=="Guide la réflexion"
    a,b=p.export(k);assert Path(a).is_file() and Path(b).is_file()
    assert p.tutor(k,"local","Que signifie la conscience ?")==feedback
    with pytest.raises(ValueError):p.tutor(k,"local","Comprendre","Réponse",feedback["exercice"])
    invalid=dict(fiche,phases=[dict(phase,extrait_cours="citation inventée"),phase])
    with pytest.raises(ValueError):p.check_fiche(invalid,names.splitlines(),course.read_text())
    (p.folder(k)/"cours.txt").write_text("altéré",encoding="utf8")
    with pytest.raises(ValueError):p.read(k)
