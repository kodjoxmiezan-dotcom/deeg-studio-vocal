import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import conseil_qualite as q
import revision_ciblee as r
import cinema_agents as cinema

def make(tmp_path):
    base=tmp_path/"base.mp4";replacement=tmp_path/"new.mp4"
    q.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=red:s=160x90:r=25","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","4","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(base)])
    q.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=blue:s=160x90:r=25","-t","2","-c:v","libx264","-pix_fmt","yuv420p",str(replacement)])
    return base,replacement

def test_inspection(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    base,_=make(tmp_path)
    with pytest.raises(ValueError):q.inspect_video(base,consent=False)
    result,file=q.inspect_video(base,consent=True)
    assert Path(file).is_file()
    assert result["decode"]=="ok"
    assert result["similar_samples"]
    assert result["lip_sync"]=="non mesuree"
    assert result["vision"]["state"]=="non_demande"
    response={"observation":"Plans similaires","continuite":"a_verifier","tenues":"inobservables","coherence":"inobservable","correction":"Vérifier les plans."}
    monkeypatch.setattr(q.planner,"models",lambda:["local"])
    def request(route,body):
        import json
        assert route=="/api/chat" and len(body["messages"][1]["images"])==5
        return {"message":{"content":json.dumps(response)}}
    monkeypatch.setattr(q.planner,"request",request)
    result,_=q.inspect_video(base,"local","Test",True)
    assert result["vision"]["result"]==response
    with pytest.raises(ValueError):q.valid_review({**response,"continuite":"certifiee"})

def test_revision(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    base,replacement=make(tmp_path)
    digest=q.pm.digest(base)
    with pytest.raises(ValueError):r.replace(base,replacement,1,3,False)
    out,report,file=r.replace(base,replacement,1,3,True)
    assert q.pm.digest(base)==digest
    assert report["frames"]==100 and report["start_frame"]==25 and report["end_frame_exclusive"]==75
    assert report["audio_packets_preserved"] and r.audio_hash(out)==r.audio_hash(base)
    assert Path(file).is_file()
    # Confirm the corrected interval is blue and the untouched portion stays red.
    import subprocess
    def color(t):
        raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",out,"-frames:v","1","-vf","scale=1:1","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True,check=True).stdout
        return list(raw)
    assert color(.5)[0]>200 and color(2)[2]>200 and color(3.5)[0]>200

def test_african_fingerprint(tmp_path,monkeypatch):
    import voix_afrique as v
    f=tmp_path/"voice.wav";f.write_bytes(b"test")
    monkeypatch.setattr(v,"resolve",lambda key:({},f))
    assert cinema.fingerprint("AF-CI-01")==q.pm.digest(f)
