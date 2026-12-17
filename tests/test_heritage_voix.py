from pathlib import Path
import sys
import json
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import heritage_voix as h
import dialogues_heritage as d
import casting_heritage as cast

def test_import_preserves_b(tmp_path,monkeypatch):
    monkeypatch.setattr(h.c,"OUT",tmp_path/"out")
    src=tmp_path/"b.wav"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=400:duration=9.4",str(src)])
    digest=h.pm.digest(src)
    with pytest.raises(ValueError):
        h.import_reference("voix-b",src,"test consent",False,digest)
    with pytest.raises(ValueError):
        h.import_reference("voix-b",src,"test consent",True,"0"*64)
    h.import_reference("voix-b",src,"test consent",True,digest)
    x,path=h.resolve("voix-b")
    assert x["duration"]==pytest.approx(9.4)
    assert x["speed"]==85 and path.read_bytes()==src.read_bytes()
    assert ("Voix B","voix-b") in cast.choices()
    with pytest.raises(ValueError):
        h.import_reference("voix-b",src,"test consent",True)
    assert len(h.catalogue())==14
    h.revoke("voix-b",True)
    assert ("Voix B","voix-b") not in cast.choices()

def test_dialogue_render(tmp_path,monkeypatch):
    monkeypatch.setattr(d.c,"OUT",tmp_path/"out")
    portraits=[]
    for i,color in enumerate(("red","green")):
        p=tmp_path/(str(i)+".png")
        Image.new("RGB",(160,90),color).save(p);portraits.append(p)
    song=tmp_path/"voice.wav"
    d.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",str(song)])
    calls=[]
    monkeypatch.setattr(cast,"choices",lambda:[("B","voix-b"),("Tanguy","tanguy")])
    monkeypatch.setattr(cast,"speak",lambda key,text,ok:calls.append(key) or str(song))
    lines=[{"speaker":0,"text":"Bonjour."},{"speaker":1,"text":"Bonjour à vous."}]
    result=d.render(["voix-b","tanguy"],portraits,lines,True)
    assert Path(result["video"]).is_file()
    assert calls==["voix-b","tanguy"]
    assert d.m.duration(result["audio"])==pytest.approx(2.4,abs=.04)
    assert "00:00:01,200 --> 00:00:02,200" in Path(result["srt"]).read_text(encoding="utf8")
    with pytest.raises(ValueError):
        d.validate([lines[0],lines[0]],2)
