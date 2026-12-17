import json
import sys
from pathlib import Path
from zipfile import ZipFile
import pytest
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import activites_structurees as a
import export_lecon as e
import studio_pedagogique as p
import scenarisation_pedagogique as s
import exercices_pedagogiques as ex
import parcours_apprenant as learn
import capsule_pedagogique as cap
from test_scenarisation_pedagogique import project

def test_offline_lesson(project,tmp_path,monkeypatch):
    key,course=project;quote=course.read_text(encoding="utf8")
    acts={"activites":[{"type":"appariement","question":"Associez.","items":["Conscience","Autrui"],"reponses":["Soi-même","Autre personne"],"feedback":"Distinguez les deux.", "extrait_cours":quote},{"type":"ordre","question":"Classez.","items":["Réponse","Question"],"reponses":["Question","Réponse"],"feedback":"La question précède la réponse.","extrait_cours":quote},{"type":"texte_a_completer","question":"Complétez.","items":["La ___ permet de se rapporter à soi-même.","La question précède la ___."],"reponses":["conscience","réponse"],"feedback":"Reprenez les notions.","extrait_cours":quote}]}
    with pytest.raises(ValueError):a.approve(key,json.dumps(acts),False)
    extra=a.approve(key,json.dumps(acts),True)
    assert len(a.load(key,extra))==3
    bank=ex.approve(key,json.dumps({"exercices":[{"type":"vrai_faux","question":q,"options":["Vrai","Faux"],"correct":0,"feedback":"Le cours le précise.","extrait_cours":quote} for q in ("Question 1 ?","Question 2 ?")]}),True)
    film=tmp_path/"film.mp4"
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=160x90:r=25","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(film)])
    asset=cap.pm.store(film)
    release={"title":"Cours <test>","discipline":"Philosophie","level":"Terminale","bank":bank,"phases":[{"phase":1,"title":"Découverte","asset":asset,"illustrated":True}]}
    monkeypatch.setattr(learn,"load",lambda k,r:release)
    with pytest.raises(ValueError):e.export(key,"release",extra,False)
    output=e.export(key,"release",extra,True)
    folder=tmp_path/"lesson";folder.mkdir()
    with ZipFile(output) as z:
        assert set(z.namelist())=={"index.html","style.css","app.js","data.js","LISEZ-MOI.txt","media/phase-1.mp4"}
        z.extractall(folder)
    assert (folder/"media/phase-1.mp4").read_bytes()==film.read_bytes()
    with sync_playwright() as w:
        browser=w.chromium.launch()
        context=browser.new_context(offline=True,viewport={"width":390,"height":844})
        page=context.new_page()
        errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto((folder/"index.html").as_uri())
        assert page.locator("#title").inner_text()=="Cours <test>"
        for i in range(2):
            page.locator("input[type=radio][value=Vrai]").check()
            page.locator("#check").click()
            assert "Bonne réponse" in page.locator("#feedback").inner_text()
            page.locator("#next").click()
        for x in acts["activites"]:
            for j,value in enumerate(x["reponses"]):page.locator("#answers select").nth(j).select_option(value)
            page.locator("#check").click()
            assert "Bonne réponse" in page.locator("#feedback").inner_text()
            page.locator("#next").click()
        assert "5 / 5" in page.locator("#question").inner_text()
        assert not errors,errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
        browser.close()
