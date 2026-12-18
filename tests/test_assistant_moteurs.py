import sys
from pathlib import Path
import json
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import assistant_moteurs as a

def test_inventory(tmp_path,monkeypatch):
    monkeypatch.setattr(a.c,"OUT",tmp_path/"out")
    monkeypatch.setattr(a.h,"report",lambda:{"gpu_pytorch":[],"ffmpeg":True,"ffprobe":True})
    calls=[]
    def get(port,route):
        calls.append((port,route))
        if port==11434:
            return {"models":[{"name":"local","size":100,"digest":"abc"},{"name":"test:cloud","size":100,"digest":"abc"}]}
        if port==8188:return {"system":{},"devices":[]}
        return {"service":"acemusic"} if route=="/api/identity" else {"readiness":"ready"}
    monkeypatch.setattr(a,"get_json",get)
    import mondo_local
    monkeypatch.setattr(mondo_local,"status",lambda consent:{"inference_testee":False})
    report,path=a.report(False)
    assert len(report["moteurs"])==13 and not calls
    assert all(not x["inference_testee"] for x in report["moteurs"])
    assert Path(path).is_file()
    report,_=a.report(True)
    ollama=next(x for x in report["moteurs"] if x["id"]=="ollama")
    assert ollama["details"]["modeles_locaux"]==["local"]
    assert len(calls)==4
    assert ollama["etat"]=="prerequis_detectes"
    assert not ollama["inference_testee"]

def test_real_ffmpeg(tmp_path,monkeypatch):
    monkeypatch.setattr(a.c,"OUT",tmp_path/"out")
    with pytest.raises(ValueError):a.smoke("ffmpeg",consent=False)
    result,out,report=a.smoke("ffmpeg",consent=True)
    assert result["etat"]=="sortie_produite",result
    assert Path(out).is_file()
    assert result["details"]["video_seconds"]==pytest.approx(2,abs=.1)
    assert json.loads(Path(report).read_text())["sha256"]==result["sha256"]

def test_failed_engine_no_fallback(tmp_path,monkeypatch):
    monkeypatch.setattr(a.c,"OUT",tmp_path/"out")
    def fail(*args):raise FileNotFoundError()
    monkeypatch.setattr(a.c,"illustrer",fail)
    result,out,report=a.smoke("sd",consent=True)
    assert result["etat"]=="echec" and out is None
    assert Path(report).is_file()
