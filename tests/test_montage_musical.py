import json
import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import montage_musical as mm

def test_attacks_and_mondo(tmp_path,monkeypatch):
    audio=tmp_path/"song.wav";audio.write_bytes(b"fixture")
    x=np.zeros(6*16000,dtype=np.float32)
    for t in (0.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5):
        x[int(t*16000):int(t*16000)+320]=.6
    monkeypatch.setattr(mm,"audio_frames",lambda path:(x,150))
    assert len(mm.attacks(x))>=10
    plan=mm.analyze(audio,3)
    assert sum(p["frames"] for p in plan["plans"])==150
    assert all(p["frames"]>=25 for p in plan["plans"])
    score=tmp_path/"score.json"
    score.write_text(json.dumps({"offset":2,"song_end":8,"tempo_bpm":120,
        "beats":[{"time":2+t} for t in (0,1.8,4.2,6)]}))
    plan=mm.analyze(audio,3,score)
    assert [p["start_frame"] for p in plan["plans"]]==[0,45,105]
    score.write_text(json.dumps({"offset":2,"song_end":9,"beats":[]}))
    with pytest.raises(ValueError):mm.analyze(audio,3,score)

def test_actual_export(tmp_path,monkeypatch):
    monkeypatch.setattr(mm.c,"OUT",tmp_path/"out")
    audio=tmp_path/"song.wav"
    mm.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=6",str(audio)])
    clips=[]
    for i,color in enumerate(("red","blue")):
        f=tmp_path/f"{i}.mp4"
        mm.m.run(["ffmpeg","-v","error","-f","lavfi","-i",f"color={color}:s=160x90:r=25","-t","4","-c:v","libx264",str(f)])
        clips.append(str(f))
    with pytest.raises(ValueError):mm.assemble(audio,clips,None,"Paysage 16:9",False)
    out,plan,report=mm.assemble(audio,clips,None,"Paysage 16:9",True)
    assert Path(out).is_file() and Path(report).is_file()
    assert plan["video_seconds"]==pytest.approx(6,abs=.06)
    assert plan["audio_seconds"]==pytest.approx(6,abs=.12)
    assert plan["output_sha256"]==mm.pm.digest(out)
    assert plan["rythme_des_mouvements"]=="non mesure"
    with pytest.raises(ValueError):mm.assemble(audio,[clips[0],clips[1]],None,"inconnu",True)
