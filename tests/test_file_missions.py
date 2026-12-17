import sys
import threading
from pathlib import Path
from types import SimpleNamespace
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import file_missions as q

@pytest.fixture
def fake(tmp_path,monkeypatch):
    monkeypatch.setattr(q.c,"OUT",tmp_path/"out")
    states={"one":{"state":"prepare"},"two":{"state":"prepare"}}
    calls=[]
    def run(key):
        calls.append(("execute",key))
        states[key]={"state":"attente"} if key=="one" else {"state":"a_valider"}
        return states[key]
    def resume(key,confirmed):
        calls.append(("resume",key))
        states[key]={"state":"a_valider"}
        return states[key]
    monkeypatch.setattr(q,"KINDS",{"creative":SimpleNamespace(read=lambda key:states[key],execute=run,resume=resume)})
    return states,calls

def test_persistence_and_fifo(fake):
    states,calls=fake
    a=q.enqueue("creative","one")
    assert q.enqueue("creative","one")["id"]==a["id"]
    q.enqueue("creative","two")
    assert q.step()
    assert calls==[("execute","one")]
    assert not q.step() # waiting task reserves the queue
    with q.db() as con:
        con.execute("UPDATE queue SET ready=0 WHERE state='waiting'")
    assert q.step() and q.step()
    assert calls==[("execute","one"),("resume","one"),("execute","two")]
    assert all(x["state"]=="done" for x in q.rows())

def test_atomic_claim(fake):
    q.enqueue("creative","one");q.enqueue("creative","two")
    found=[]
    threads=[threading.Thread(target=lambda:found.append(q.claim())) for _ in range(6)]
    for t in threads:t.start()
    for t in threads:t.join()
    assert len(found)==6
    assert len([x for x in found if x])==1
    assert q.owns("creative","one")
    with pytest.raises(ValueError):
        q.assert_manual("creative","one")
    assert q.claim() is None

def test_interruption(fake):
    states,_=fake
    a=q.enqueue("creative","one")
    q.claim()
    states["one"]={"state":"en_cours"}
    with pytest.raises(ValueError):
        q.release_after_check(a["id"],True)
    with pytest.raises(ValueError):
        q.abandon(a["id"],False)
    states["one"]={"state":"attente"}
    q.release_after_check(a["id"],True)
    assert q.step()
    assert q.rows()[0]["state"]=="done"

def test_uncertain_external_job(fake):
    states,calls=fake
    q.enqueue("creative","one");q.enqueue("creative","two")
    states["one"]={"state":"echec","jobs":{"music":{"state":"uncertain"}}}
    # Existing failure should not automatically start another generation.
    assert q.step()
    assert not calls
    assert not q.step()
    assert any(x["state"]=="blocked" for x in q.rows())
