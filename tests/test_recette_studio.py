import sys
from pathlib import Path
import json
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import recette_studio as r

def test_recipe(tmp_path,monkeypatch):
    monkeypatch.setattr(r.c,"OUT",tmp_path/"out")
    evidence,artifact,report=r.engine.smoke("ffmpeg",consent=True)
    assert evidence["etat"]=="sortie_produite",evidence
    with pytest.raises(ValueError):r.evaluate(False,*[None]*(2*len(r.REQUIRED)))
    result,path=r.evaluate(True,report,artifact,*[None]*(2*(len(r.REQUIRED)-1)))
    assert result["preuves_coherentes"]==1 and Path(path).is_file()
    assert result["etat"]=="recette_generale_non_homologuee"
    Path(artifact).write_bytes(b"altered")
    result,_=r.evaluate(True,report,artifact,*[None]*(2*(len(r.REQUIRED)-1)))
    assert result["preuves_coherentes"]==0
    assert result["preuves"][0]["etat"]=="non_confirme"
