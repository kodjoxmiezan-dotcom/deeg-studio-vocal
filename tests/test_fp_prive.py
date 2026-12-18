import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import fp_prive as fp

def test_absent(monkeypatch, tmp_path):
    monkeypatch.setenv("EBOULE_PED09_DIR", str(tmp_path))
    with pytest.raises(ValueError, match="absent"):
        fp.inspect("C2L1_A", True)
    with pytest.raises(ValueError, match="explicitement"):
        fp.inspect("C2L1_A", False)
    with pytest.raises(ValueError, match="non reconnu"):
        fp.inspect("../autre", True)
    (tmp_path/"ped08.py").write_text("raise RuntimeError('ne pas executer')")
    with pytest.raises(ValueError, match="non reconnue"):
        fp.inspect("C2L1_CDE", True)

def test_gate_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(fp, "package", lambda: tmp_path)
    def run(folder, command, *args):
        if command=="audit": return 0, {"modules": 14}
        if command=="statut-fp": return 0, {"ok": True}
        return 2, {"autorise": False}
    monkeypatch.setattr(fp, "_call", run)
    assert fp.inspect("C2L1_A", True)["statut"]=="BLOQUÉ"
    with pytest.raises(ValueError, match="production interdite"):
        fp.require_approved("C2L1_A", True)

def test_no_false_approval(monkeypatch, tmp_path):
    monkeypatch.setattr(fp, "package", lambda: tmp_path)
    monkeypatch.setattr(fp, "_call", lambda *_: (0, {"ok":True, "autorise":True}))
    report=fp.require_approved("C2L1_CDE", True)
    assert report["autorise"] and not report["production_lancee"]
