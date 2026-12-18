import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qualification_externe as q

def test_ace_receipt_only_once(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    seen=[]
    def submit(*args):
        seen.append(args)
        # The receipt is durable before POST.
        assert q.read(q.jobs()[0])["etat"]=="soumission_incertaine"
        return "a"*32
    monkeypatch.setattr(q.ace,"submit",submit)
    with pytest.raises(ValueError):q.launch("ace",None,False)
    r,_=q.launch("ace",None,True)
    assert r["etat"]=="soumis" and len(seen)==1
    monkeypatch.setattr(q.ace,"collect",lambda k:None)
    state,f,_=q.collect(r["id"],True)
    assert state["etat"]=="attente" and f is None and len(seen)==1
    # A real synthetic WAV tests the output verifier; the service itself is mocked.
    wave=q.fixture_audio("wan")
    monkeypatch.setattr(q.ace,"collect",lambda k:wave)
    state,f,_=q.collect(r["id"],True)
    assert state["etat"]=="sortie_produite" and q.pm.digest(f)==state["sha256"]
    assert q.collect(r["id"],True)[1]==f and len(seen)==1

def test_uncertain_no_resubmit(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    def fail(*args):raise OSError()
    monkeypatch.setattr(q.ace,"submit",fail)
    r,_=q.launch("ace",None,True)
    assert r["etat"]=="soumission_incertaine"
    def forbidden(*args):raise AssertionError("No collection on uncertain request")
    monkeypatch.setattr(q.ace,"collect",forbidden)
    assert q.collect(r["id"],True)[0]["etat"]=="soumission_incertaine"

def test_mondo_readonly(monkeypatch):
    import mondo_local as mm
    import io
    seen=[]
    class Opener:
        def open(self,req,timeout):
            seen.append((req.full_url,req.get_method(),timeout))
            return io.BytesIO(b'{"runtime":{"python_executable":"private-path"},"prompts_ready":true,"token":"secret"}')
    monkeypatch.setattr(mm,"build_opener",lambda *a:Opener())
    with pytest.raises(ValueError):mm.status(False)
    assert seen==[]
    r=mm.status(True)
    assert seen==[("http://127.0.0.1:8091/api/status","GET",5)] and r["prompts_prets"]
    assert "token" not in r and "private-path" not in str(r) and not r["inference_testee"]
