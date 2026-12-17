import json
from pathlib import Path
import shutil
import sys

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import montage as m
import regie as r


@pytest.fixture
def pictures(tmp_path, monkeypatch):
    monkeypatch.setattr(m.c, "OUT", tmp_path / "studio")
    paths = [tmp_path / f"image {color}.png" for color in ("red", "blue")]
    for p, color in zip(paths, ("red", "blue")):
        Image.new("RGB", (320,180),color).save(p)
    return paths


def test_sync(pictures):
    raw = json.loads(r.sync(pictures,4))
    raw["shots"].reverse()
    raw["shots"][0].update(length=25,move="in")
    state = r.sync(pictures,5,json.dumps(raw))
    assert json.loads(state)["shots"] == raw["shots"]
    assert json.loads(r.sync([],4,state))["shots"] == []
    with pytest.raises(ValueError,match="Source absente"):
        r.plan_for(pictures[:1],state,0)


def test_overlap(pictures):
    raw = json.loads(r.sync(pictures,1))
    raw["shots"][0].update(effect="fade",fade=70)
    plan, duration, extra = r.plan_for(pictures,json.dumps(raw),2)
    assert plan[0]["overlap"] == 12 and extra==12 and duration==2
    raw["shots"][0]["move"] = "unknown"
    with pytest.raises(ValueError):
        r.plan_for(pictures,json.dumps(raw),0)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),reason="FFmpeg requis")
@pytest.mark.parametrize("transition,move", list(zip(r.TRANS, r.MOVES[1:]+("still",))))
def test_export_clip(pictures, tmp_path, transition, move):
    movie = tmp_path/"clip test.mp4"
    m.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=160x120:rate=25",
           "-f","lavfi","-i","sine=duration=1","-t","1","-c:v","libx264","-c:a","aac",str(movie)])
    paths = [pictures[0],movie,pictures[1]]
    raw = json.loads(r.sync(paths,1))
    assert raw["media"][1]["sound"]
    raw["shots"][0].update(length=12,move=move,effect=transition,fade=5)
    raw["shots"][1].update(start=5,length=13,move=move,effect="fade",fade=5)
    raw["shots"][2].update(length=12)
    path, _ = m.export(paths,frise=json.dumps(raw))
    frames,sound = r.probe(path)
    assert frames == (32 if transition=="cut" else 27) and sound
    raw["shots"][1]["start"] = 24
    with pytest.raises(ValueError):
        r.plan_for(paths,json.dumps(raw),0)
