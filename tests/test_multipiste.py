from pathlib import Path
import sys
import pytest
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import multipiste as m
import retouches_locales as r


def test_multipiste(tmp_path,monkeypatch):
    monkeypatch.setattr(m.c,"OUT",tmp_path/"out")
    base=tmp_path/"base.mp4"
    m.m.run(["ffmpeg","-v","error","-f","lavfi","-i","color=red:s=160x90:r=25",
             "-t","2","-c:v","libx264",str(base)])
    image=tmp_path/"logo.png"
    Image.new("RGB",(32,32),"lime").save(image)
    audio=tmp_path/"voice.wav"
    m.m.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1",str(audio)])
    data=m.make(base,[["Vidéo / image",image,.4,.8,0,0,50,0],
                      ["Audio",audio,.5,1,0,0,100,50]],"Film","720p")
    key=m.save(data)
    assert m.load(key)==data
    output=m.render(data)
    assert m.duration(output,"v:0")==pytest.approx(2,abs=.08)
    assert m.duration(output,"a:0")==pytest.approx(2,abs=.08)
    # Verify actual composited frames: the overlay is green at t=.8,
    # red before and after the overlay interval.
    import subprocess
    for t,green in [(0.1,False),(.8,True),(1.6,False)]:
        frame=subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",output,
             "-vf","crop=2:2:20:20,format=rgb24","-frames:v","1","-f","rawvideo","-"])
        assert len(frame)==12
        assert (frame[1]>frame[0])==green
    import opentimelineio as otio
    f=m.export_otio(data)
    timeline=otio.adapters.read_from_file(f)
    assert len(timeline.tracks)==3
    assert timeline.tracks[1][0].duration().to_seconds()==pytest.approx(.4)
    assert timeline.tracks[2][1].duration().to_seconds()==pytest.approx(1)
    with pytest.raises(ValueError):
        m.make(base,[["Audio",audio,1.9,1,0,0,100,50]])


def test_upscale(tmp_path,monkeypatch):
    monkeypatch.setattr(r.c,"OUT",tmp_path/"out")
    src=tmp_path/"image.png"
    Image.new("RGB",(32,20),"blue").save(src)
    path=r.upscale(src,2,"Classique")
    with Image.open(path) as im:
        assert im.size==(64,40)
    with pytest.raises(ValueError):
        r.upscale(src,2,"Real-ESRGAN local")
    audio=tmp_path/"song.wav"
    audio.touch()
    with pytest.raises(ValueError,match="Demucs"):
        r.separate(audio)
