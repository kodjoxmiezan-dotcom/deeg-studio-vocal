from pathlib import Path
import json
import sys
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import cinema_agents as c
import comfy_studio as comfy
import benchmark_cinema as bench

def test_local_audio(tmp_path,monkeypatch):
    src=tmp_path/"audio.wav"
    c.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",
             "-c:a","pcm_s16le",str(src)])
    folder=tmp_path/"input";folder.mkdir()
    monkeypatch.setenv("EBOULE_COMFY_INPUT_DIR",str(folder))
    with pytest.raises(ValueError):
        comfy.stage_audio("Local",src,False)
    with pytest.raises(ValueError):
        comfy.stage_audio("Serveur privé",src,True)
    name=comfy.stage_audio("Local",src,True)
    assert (folder/name).read_bytes()==src.read_bytes()
    assert name.startswith("eboule-dialogue-")

def test_cinema_render(tmp_path,monkeypatch):
    monkeypatch.setattr(c.c,"OUT",tmp_path/"out")
    portraits=[]
    for i,color in enumerate(("red","green")):
        path=tmp_path/f"{i}.png"
        Image.new("RGB",(160,90),color).save(path);portraits.append(path)
    wav=tmp_path/"voice.wav"
    c.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",str(wav)])
    videos=[]
    for i,color in enumerate(("red","green")):
        clip=tmp_path/f"clip-{i}.mp4"
        c.m.run(["ffmpeg","-v","error","-f","lavfi","-i",f"color={color}:s=160x90:r=25",
                 "-t","2","-c:v","libx264",str(clip)])
        videos.append(clip)
    profile={"kind":"video","graph":{"1":{"class_type":"Test","inputs":{"image":"","audio":"","text":"","duration":2}}},
             "bindings":{"reference":["1","image"],"audio_reference":["1","audio"],"prompt":["1","text"],"duration":["1","duration"]}}
    comfy.write_json(comfy.root()/"profils"/"test.json",profile)
    monkeypatch.setattr(comfy,"validate_profile",lambda *args:{"compatible_noeuds":True})
    monkeypatch.setattr(c.cast,"choices",lambda:[("B","voix-b"),("Tanguy","tanguy")])
    monkeypatch.setattr(c,"fingerprint",lambda key:"ref-"+key)
    monkeypatch.setattr(c.dialogue,"script",lambda *args:[{"speaker":0,"text":"Bonjour."},{"speaker":1,"text":"Salut."}])
    monkeypatch.setattr(c.cast,"speak",lambda *args:str(wav))
    calls=[]
    def submit(*args,**kwargs):
        assert Path(kwargs["audio_reference"]).is_file()
        calls.append((args,kwargs))
        return str(len(calls)-1)
    monkeypatch.setattr(comfy,"submit",submit)
    monkeypatch.setattr(comfy,"collect",lambda key,consent:("Production récupérée",[str(videos[int(key)])]))
    key=c.create("Dialogue","local",["voix-b","tanguy"],portraits,"test",True)
    r=c.execute(key)
    assert r["state"]=="a_valider",r
    assert Path(r["output"]["video"]).is_file()
    assert r["output"]["seconds"]==pytest.approx(2.4)
    assert r["stages"]["controle-final"]["value"]["audio_seconds"]==pytest.approx(2.4,abs=.15)
    assert len(calls)==2
    assert c.execute(key)["state"]=="a_valider" and len(calls)==2
    assert bench.estimate("test",2,2.4)["mesures"]==1
    assert c.validate(key)["state"]=="valide"
    with pytest.raises(ValueError,match="trop courte"):
        c.check_clip(videos[0],3)

def test_no_duplicate_on_uncertain(tmp_path,monkeypatch):
    monkeypatch.setattr(c.c,"OUT",tmp_path/"out")
    r={"id":"a"*32,"jobs":{},"profile":"test"}
    calls=[]
    def fail(*args,**kwargs):
        calls.append(1);raise OSError("connexion interrompue")
    monkeypatch.setattr(comfy,"submit",fail)
    with pytest.raises(OSError):
        c.animate(r,0,"portrait.png","voice.wav",2)
    with pytest.raises(ValueError,match="incertaine"):
        c.animate(c.read(r["id"]),0,"portrait.png","voice.wav",2)
    assert len(calls)==1

def test_benchmark(tmp_path,monkeypatch):
    monkeypatch.setattr(c.c,"OUT",tmp_path/"out")
    monkeypatch.setattr(bench.hybride,"encoding",lambda mode:("libx264",["-preset","ultrafast"]))
    report=bench.benchmark()
    assert len(report["tests"])==2
    assert all(r["images_par_seconde"]>0 for r in report["tests"])
    assert c.jobs()==[]
    assert bench.estimate("absent",3,10)["delai_indicatif_secondes"] is None
