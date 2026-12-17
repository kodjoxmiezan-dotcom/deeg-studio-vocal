import sys
import json
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import capsule_pedagogique as cap
import exercices_pedagogiques as ex
import scenarisation_pedagogique as s
import studio_pedagogique as p
from test_scenarisation_pedagogique import project

def test_board_and_montage(project,monkeypatch,tmp_path):
    key,_=project
    raw=s.prepare(key,"Enseignante","",180,3,True)
    _,path=s.validate(key,raw,True)
    board=cap.preview_board(key,path,1,True)
    assert Path(board).is_file()
    assert cap.cinema.probe(board,"video")>=3
    # Real synthetic media fixture, not neural footage.
    video=tmp_path/"test.mp4";wav=tmp_path/"test.wav"
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=160x90:r=25","-t","1","-c:v","libx264","-pix_fmt","yuv420p",str(video)])
    cap.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","1","-ac","1",str(wav)])
    va=cap.pm.store(video);aa=cap.pm.store(wav)
    lines=s.spoken_batch(key,path,1)
    stages={}
    for i in range(len(lines)):
        stages[f"voix-{i}"]={"value":{"asset":aa,"frames":25,"speech":.8}}
        stages[f"animation-{i}"]={"value":va}
    monkeypatch.setattr(cap.cinema,"read",lambda key:{"state":"valide","scripted_lines":lines,"stages":stages})
    with pytest.raises(ValueError):cap.assemble(key,path,1,"fixture",[],False,True)
    result,sub,report,evidence=cap.assemble(key,path,1,"fixture",[],True,True)
    assert Path(result).is_file() and Path(evidence).is_file()
    assert report["state"]=="a_valider"
    assert len(report["plans"])==12 and sum(x["mode"]=="tableau_illustre" for x in report["plans"])==5
    assert lines[0]["text"] in Path(sub).read_text(encoding="utf8")
    assert abs(cap.cinema.probe(result,"video")-report["seconds"])<.15
    assert abs(cap.cinema.probe(result,"audio")-report["seconds"])<.3

def test_exercises(project,monkeypatch):
    key,course=project
    quote=course.read_text(encoding="utf8")
    data={"exercices":[{"type":"qcm","question":"À qui se rapporte la conscience ?","options":["Autrui","Soi-même","Un objet","Personne"],"correct":1,"feedback":"La conscience permet de se rapporter à soi-même.","extrait_cours":quote},
        {"type":"vrai_faux","question":"La conscience permet-elle un rapport à soi-même ?","options":["Vrai","Faux"],"correct":0,"feedback":"Le cours l'indique explicitement.","extrait_cours":quote}]}
    monkeypatch.setattr(p,"ask",lambda *args:data)
    raw=ex.generate(key,"local",2)
    with pytest.raises(ValueError):ex.approve(key,raw,False)
    bank=ex.approve(key,raw,True);state=ex.start(key,bank)
    for _ in range(2):
        e=data["exercices"][state["order"][state["position"]]]
        q,opts=ex.question(state);assert q==e["question"]
        state,res=ex.answer(state,opts[e["correct"]]);assert res["correct"]
    assert state["score"]==2 and ex.question(state) is None
    with pytest.raises(ValueError):ex.answer(state,"Vrai")
    data["exercices"][0]["extrait_cours"]="Citation inexistante."
    with pytest.raises(ValueError):ex.checked(data,quote)
