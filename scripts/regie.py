"""Préparation de la frise et montage vidéo à la précision d’une image."""
from pathlib import Path
from io import BytesIO
import base64
import hashlib
import json
import math
import subprocess
from PIL import Image, ImageOps

FPS = 25
CLIPS = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}
TRANS = {"cut": "", "fade": "fade", "black": "fadeblack", "wipe": "wipeleft",
         "slide": "slideleft", "circle": "circleopen"}
MOVES = ("still", "in", "out", "left", "right", "up", "down")


def ident(path):
    return hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:24]


def probe(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                             "-show_entries", "stream=codec_type,duration:format=duration",
                             "-of", "json", str(path)], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError("Clip illisible : " + Path(path).name)
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    if not video:
        raise ValueError("Aucune image vidéo dans " + Path(path).name)
    length = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if not math.isfinite(length) or length < .04:
        raise ValueError("Durée du clip invalide.")
    return int(length*FPS+1e-5), any(s["codec_type"] == "audio" for s in streams)


def source(path, secs):
    path = Path(path)
    frames, sound = 0, False
    if path.suffix.lower() in CLIPS:
        frames, sound = probe(path)
        pic = subprocess.run(["ffmpeg","-v","error","-nostdin","-protocol_whitelist","file,pipe",
                              "-i",str(path),"-frames:v","1","-vf","scale=240:144:force_original_aspect_ratio=decrease",
                              "-f","image2pipe","-vcodec","mjpeg","pipe:1"],capture_output=True,timeout=40)
        if not pic.stdout:
            raise ValueError("Impossible de lire la vignette du clip.")
        thumb = pic.stdout
    else:
        with Image.open(path) as im:
            im.thumbnail((240,144))
            buf = BytesIO()
            ImageOps.exif_transpose(im).convert("RGB").save(buf,"JPEG",quality=78)
            thumb = buf.getvalue()
    return dict(id=ident(path),name=path.name,frames=frames,sound=sound,
                thumb=base64.b64encode(thumb).decode("ascii"),
                length=frames or int(secs*FPS))


def fresh(item):
    return dict(id=item["id"],length=item["length"],start=0,move="still",effect="cut",fade=12)


def sync(paths, secs, previous="", example=False):
    data = json.loads(previous or "{}")
    existing = {s["id"]:s for s in data.get("media", [])}
    media = [existing.get(ident(p)) or source(p,secs) for p in paths]
    if example:
        shots = [fresh(item) for item in media]
        if len(shots)==3 and media[1]["frames"]>=210:
            shots[0].update(length=85,effect="fade",fade=15)
            shots[1].update(start=70,length=135,effect="wipe",fade=15,move="out")
            shots[2].update(length=128,move="in")
        else:
            shots[0].update(length=95,effect="fade",fade=15)
            shots[1].update(length=238,move="in")
    else:
        ids = {item["id"] for item in media}
        shots = [x for x in data.get("shots",[]) if x["id"] in ids]
        shots.extend(fresh(item) for item in media if item["id"] not in existing)
    return json.dumps(dict(media=media,shots=shots),ensure_ascii=False)


def plan_for(paths, raw, minimum):
    data = json.loads(raw)
    available = {ident(p):Path(p).resolve() for p in paths}
    shots = data["shots"]
    if not shots or len(shots) > 150:
        raise ValueError("Ajoutez entre 1 et 150 plans sur la frise.")
    plan, info = [], {}
    for shot in shots:
        path = available.get(shot["id"])
        if not path:
            raise ValueError("Source absente. Actualisez la bibliothèque.")
        if path not in info:
            info[path] = probe(path) if path.suffix.lower() in CLIPS else (0,False)
        frames, sound = info[path]
        length, start = int(shot["length"]), int(shot["start"])
        if length < 1 or start < 0 or (frames and start+length > frames) or (not frames and start):
            raise ValueError("Vérifiez le début et la durée du plan " + path.name)
        if shot["effect"] not in TRANS or shot["move"] not in MOVES:
            raise ValueError("Effet non reconnu.")
        plan.append(dict(path=path,clip=bool(frames),sound=sound,start=start,length=length,
                         move=shot["move"],effect=shot["effect"],fade=max(1,min(75,int(shot["fade"])))))
    for i, item in enumerate(plan):
        item["overlap"] = (min(item["fade"],item["length"]//2,plan[i+1]["length"]//2)
                           if i+1 < len(plan) and item["effect"] != "cut" else 0)
    count = sum(x["length"]-x["overlap"] for x in plan)
    extra = max(0, math.ceil(minimum*FPS)-count)
    if count+extra > 3600*FPS:
        raise ValueError("L’export est limité à une heure.")
    return plan, (count+extra)/FPS, extra


def movement(move, count, w, h, clip):
    if move == "still":
        return ""
    progress = f"(0.5-0.5*cos(PI*on/{max(1,count-1)}))"
    z = {"in":"1+0.16*"+progress,"out":"1.16-0.16*"+progress}.get(move,"1.16")
    x, y = "(iw-iw/zoom)", "(ih-ih/zoom)"
    def coord(span, first, reverse):
        return span + "*" + (progress if move==first else "(1-"+progress+")" if move==reverse else "0.5")
    return (f",scale={w*2}:{h*2}:flags=bicubic,format=yuv444p,"
            f"zoompan=z='{z}':x='{coord(x,'right','left')}':y='{coord(y,'down','up')}':"
            f"d={1 if clip else count}:s={w}x{h}:fps={FPS}")


def graph(plan, size, extra, folder, prepare, gain):
    w,h = size
    args, filters = [], []
    for i, s in enumerate(plan):
        n, path = s["length"], s["path"]
        if s["clip"]:
            args += ["-threads","2","-protocol_whitelist","file,pipe","-ss",str(s["start"]/FPS),"-i",str(path)]
            chain = (f"[{i}:v:0]setpts=PTS-STARTPTS,fps={FPS},scale={w}:{h}:force_original_aspect_ratio=decrease:"
                     f"force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x112e33,"
                     f"tpad=stop_mode=clone:stop_duration={n/FPS},trim=end_frame={n}")
        else:
            name = f"image{i}.png"
            prepare(path,size,folder/name)
            args += ["-threads","1","-i",name]
            chain = f"[{i}:v]setsar=1"
            if s["move"] == "still":
                chain += f",loop=loop={n-1}:size=1:start=0"
        chain += movement(s["move"],n,w,h,s["clip"])
        filters.append(chain + f",setsar=1,format=yuv444p,settb=1/{FPS},setpts=N,fps={FPS}[v{i}]")
        audio = (f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,volume={gain/100},apad"
                 if s["sound"] and gain else "anullsrc=r=48000:cl=stereo")
        filters.append(audio+f",atrim=end_sample={n*1920},asetpts=N/SR/TB[s{i}]")
    v, a, pos = "v0", "s0", plan[0]["length"]
    for i in range(1,len(plan)):
        prev = plan[i-1]
        overlap = prev["overlap"]
        vf, af = "concat=n=2:v=1:a=0", "concat=n=2:v=0:a=1"
        if overlap:
            vf = f"xfade=transition={TRANS[prev['effect']]}:duration={overlap/FPS}:offset={(pos-overlap)/FPS}"
            af = f"acrossfade=ns={overlap*1920}"
        filters.extend([f"[{v}][v{i}]{vf},settb=1/{FPS},setpts=N,fps={FPS}[x{i}]",
                        f"[{a}][s{i}]{af}[y{i}]"])
        v,a = f"x{i}",f"y{i}"
        pos += plan[i]["length"]-overlap
    filters.append(f"[{a}]apad,atrim=end_sample={(pos+extra)*1920}[original]")
    video = f"[{v}]tpad=stop_mode=clone:stop={extra+1},trim=end_frame={pos+extra},setsar=1"
    return args, filters, video
