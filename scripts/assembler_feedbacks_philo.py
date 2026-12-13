"""Build a complete MP3 and exact PCM timing per finished Philo board."""
import argparse, hashlib, json, os, subprocess, tempfile, wave
from pathlib import Path
RATE=24000
def sha(data): return hashlib.sha256(data).hexdigest()
def atomic_json(p,obj):
    t=p.with_suffix(".tmp");t.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8");os.replace(t,p)
def assemble(root, board_id=None):
    out=root/"MP3_tableaux";out.mkdir(exist_ok=True)
    cache=(root/"cache").resolve()
    for f in sorted((root/"tableaux").glob("F*.json")):
        if board_id is not None and f.stem != board_id: continue
        board=json.loads(f.read_text(encoding="utf-8"))
        items=board["segments"]
        files=[(f.parent/s["audio"]).resolve() for s in items]
        assert all(x.parent==cache and x.is_file() for x in files)
        signature=sha(json.dumps([board["id"],[(s["id"],sha(x.read_bytes())) for s,x in zip(items,files)]],ensure_ascii=False).encode())
        dst=out/(board["id"]+".mp3"); meta=out/(board["id"]+".json")
        if dst.is_file() and meta.is_file():
            old=json.loads(meta.read_text())
            if old.get("signature")==signature and old.get("mp3_sha256")==sha(dst.read_bytes()):continue
        timeline=[]; cursor=0
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/"board.wav"; encoded=Path(td)/"board.mp3"
            with wave.open(str(raw),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE)
                for s,src in zip(items,files):
                    pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(src),"-f","s16le","-ac","1","-ar",str(RATE),"-"])
                    assert pcm and len(pcm)%2==0
                    samples=len(pcm)//2
                    timeline.append(dict(id=s["id"],kind=s["kind"],visual_index=s["visual_index"],start_sample=cursor,end_sample=cursor+samples,start_s=round(cursor/RATE,6),duration_s=round(samples/RATE,6)))
                    w.writeframesraw(pcm);cursor+=samples
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(raw),"-codec:a","libmp3lame","-b:a","64k",str(encoded)],check=True)
            subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(encoded),"-f","null","-"],check=True)
            pending=dst.with_suffix(".tmp");pending.write_bytes(encoded.read_bytes());os.replace(pending,dst)
        atomic_json(meta,dict(id=board["id"],question=board["question"],original_duration_s=board["original_duration_s"],duration_s=cursor/RATE,sample_rate=RATE,segments=timeline,signature=signature,mp3_sha256=sha(dst.read_bytes()),validation_auditive=False))
        print("MP3 COMPLET",board["id"],round(cursor/RATE,2),"s",flush=True)
    if board_id is None: print("MP3 complets sur disque :",len(list(out.glob("F*.mp3"))),"/ 400")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();assemble(a.out)
