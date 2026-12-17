from pathlib import Path
import json
import sys
import pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import projets_montage as p
import regie

def settings():
    return dict(default=4, ratio="Paysage 16:9", vg=100, mg=18, cg=100)

def test_versions_and_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(p.c, "OUT", tmp_path/"sorties")
    source = tmp_path/"photo.png"
    Image.new("RGB", (32,32), "red").save(source)
    raw = regie.sync([source], 4)
    key = p.save("Mon film", None, [source], None, None, None, raw, settings())
    data = json.loads(raw)
    data["shots"][0]["length"] = 70
    key2 = p.save("Mon film", key.split("/")[0], [source], None, None, None,
                  json.dumps(data), settings())
    source.unlink()
    assert len(list(p.assets().iterdir())) == 1
    assert len(p.versions()) == 2
    x, paths, audio, restored = p.load(key)
    assert json.loads(restored)["shots"][0]["length"] == 100
    assert json.loads(p.load(key2)[3])["shots"][0]["length"] == 70
    assert regie.plan_for(paths, restored, 0)[1] == 4
    assert p.preview(restored, paths, None, None, None, settings())

def test_corruption_and_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(p.c, "OUT", tmp_path/"sorties")
    image = tmp_path/"image.png"
    Image.new("RGB", (8,8)).save(image)
    key = p.save("Test", None, [image], None, None, None,
                 regie.sync([image], 4), settings())
    next(p.assets().iterdir()).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="endommag"):
        p.load(key)
    with pytest.raises(ValueError):
        p.load("../anything")
