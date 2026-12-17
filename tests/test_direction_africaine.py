import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import direction_africaine as d

def test_catalogue():
    assert len(d.choices("characters"))==12
    assert len(d.choices("outfits"))==16
    assert len(d.choices("templates"))==8
    for _,key in d.choices("templates"):
        a,b=d.default_selection(key)
        assert d.compose(key,a,b)
    text=d.compose("excellence","chorale","scolaire-f")
    assert "kaki" in text and "11 cm" in text and "bleu marine" in text
    assert "non réglementaire" in d.compose("danse-scolaire","danse-eleves","choreo-f")
    with pytest.raises(ValueError):d.compose("excellence","eleve-g","soiree")
    with pytest.raises(ValueError):d.compose("excellence","eleve-g","scolaire-f")
    with pytest.raises(ValueError):d.compose("gala","chanteuse","scolaire-f")

def test_voice_targets():
    x=d.voice_targets()
    assert x["cibles"]==100 and x["voix_nouvelles_homologuees"]==0
    assert len({p["id"] for p in x["profils"]})==100
    assert all(p["reference"] is None and p["consentement"] is None for p in x["profils"])
