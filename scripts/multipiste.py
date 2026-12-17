"""Composition multipiste locale complémentaire au montage Codex."""
from pathlib import Path
import json
import math
from uuid import uuid4
import creation as c
import montage as m
import projets_montage as pm
import comfy_studio as storage

FPS=25
KINDS={"Vidéo / image":{".png",".jpg",".jpeg",".webp",".mp4",".mov",".mkv",".webm",".m4v"},
       "Audio":{".wav",".mp3",".m4a",".aac",".flac"}}
SIZES={"720p":(1280,720),"1080p":(1920,1080),"4K":(3840,2160)}


def folder():
    return pm.root()/"multipiste"


def number(value,lo,hi):
    n=float(value)
    if not math.isfinite(n) or not lo<=n<=hi:
        raise ValueError("Réglage numérique hors limites.")
    return n


def seconds(value,lo=0,hi=3600):
    return round(number(value,lo,hi)*FPS)/FPS


def duration(path,stream):
    data=json.loads(m.run(["ffprobe","-v","error","-protocol_whitelist","file,pipe",
        "-select_streams",stream,"-show_entries","stream=duration:format=duration","-of","json",str(path)]))
    if not data.get("streams"):
        return 0
    s=data["streams"][0].get("duration")
    return float(s if s and s!="N/A" else data.get("format",{}).get("duration",0))


def make(base, rows, title="Composition", quality="1080p"):
    base=Path(base or "")
    if not base.is_file() or base.suffix.lower() not in {".mp4",".mov",".mkv",".webm",".m4v"}:
        raise ValueError("Choisissez le MP4 issu du montage principal ou un clip de base.")
    total=seconds(duration(base,"v:0"),.04)
    if quality not in SIZES:
        raise ValueError("Résolution inconnue.")
    if len(rows)>12:
        raise ValueError("Douze pistes complémentaires maximum.")
    tracks=[]
    for row in rows:
        kind,path,start,length,x,y,width,gain=row
        path=Path(path or "")
        if not path.is_file() or path.suffix.lower() not in KINDS.get(kind,set()):
            raise ValueError("Média de piste incompatible.")
        start=seconds(start,0,total)
        length=seconds(length,.04,total-start)
        still=path.suffix.lower() in {".png",".jpg",".jpeg",".webp"}
        if not still:
            actual=duration(path,"a:0" if kind=="Audio" else "v:0")
            if actual+.04<length:
                raise ValueError("Un média est plus court que sa piste.")
        tracks.append(dict(kind=kind,asset=pm.store(path),name=path.name,start=start,length=length,
                           x=number(x,0,100),y=number(y,0,100),width=number(width,5,100),
                           gain=number(gain,0,150)))
    return dict(schema=1,title=str(title)[:100],quality=quality,base=pm.store(base),
                total=total,tracks=tracks)


def save(data):
    key=uuid4().hex
    storage.write_json(folder()/(key+".json"),data)
    return key


def load(key):
    return json.loads((folder()/(pm.checked(key)+".json")).read_text(encoding="utf8"))


def versions():
    return [(p.stem,p.stem) for p in sorted(folder().glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)]


def render(data):
    if data.get("schema")!=1 or data["quality"] not in SIZES or len(data["tracks"])>12:
        raise ValueError("Composition non valide.")
    total=seconds(data["total"],.04)
    base=pm.resolve_asset(data["base"])
    w,h=SIZES[data["quality"]]
    args=["ffmpeg","-nostdin","-v","error","-filter_complex_threads","1","-protocol_whitelist","file,pipe","-i",base]
    filters=[f"[0:v]fps=25,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,setpts=PTS-STARTPTS[v0]"]
    audio=[]
    if duration(base,"a:0"):
        filters.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={total}[a0]")
        audio.append("[a0]")
    prev="v0"
    for i,t in enumerate(data["tracks"],1):
        path=pm.resolve_asset(t["asset"])
        kind=t["kind"]
        if Path(path).suffix.lower() not in KINDS.get(kind,set()):
            raise ValueError("Type de média invalide.")
        start=seconds(t["start"],0,total)
        length=seconds(t["length"],.04,total-start)
        still=Path(path).suffix.lower() in {".png",".jpg",".jpeg",".webp"}
        if still:
            args+=["-loop","1","-framerate","25","-t",str(length)]
        args+=["-protocol_whitelist","file,pipe","-i",path]
        if kind=="Audio":
            gain=number(t["gain"],0,150)/100
            filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={length},asetpts=PTS-STARTPTS,volume={gain},adelay={round(start*1000)}:all=1,apad,atrim=duration={total}[a{i}]")
            audio.append(f"[a{i}]")
        else:
            width=max(2,round(w*number(t["width"],5,100)/200)*2)
            x=number(t["x"],0,100)/100
            y=number(t["y"],0,100)/100
            filters.append(f"[{i}:v]fps=25,scale={width}:-2,format=rgba,trim=duration={length},setpts=PTS-STARTPTS+{start}/TB[o{i}]")
            filters.append(f"[{prev}][o{i}]overlay=x='(W-w)*{x}':y='(H-h)*{y}':eof_action=pass:repeatlast=0:enable='gte(t,{start})*lt(t,{start+length})'[v{i}]")
            prev=f"v{i}"
    if audio:
        filters.append("".join(audio)+f"amix=inputs={len(audio)}:normalize=0,alimiter=limit=0.95[outa]")
    else:
        filters.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={total}[outa]")
    target=c.destination("multipiste","mp4")
    tmp=target.with_suffix(".part.mp4")
    try:
        m.run(args+["-filter_complex",";".join(filters),"-map",f"[{prev}]","-map","[outa]",
                    "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                    "-c:a","aac","-t",str(total),"-movflags","+faststart",str(tmp)])
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    return str(target)


def export_otio(data):
    import opentimelineio as otio
    R=otio.opentime.RationalTime
    def tr(start,length):
        return otio.opentime.TimeRange(R(round(start*FPS),FPS),R(round(length*FPS),FPS))
    timeline=otio.schema.Timeline(name=data["title"])
    base=pm.resolve_asset(data["base"])
    track=otio.schema.Track(name="Vidéo principale",kind=otio.schema.TrackKind.Video)
    track.append(otio.schema.Clip(name="Base",media_reference=otio.schema.ExternalReference(target_url=Path(base).as_uri()),source_range=tr(0,data["total"])))
    timeline.tracks.append(track)
    for i,t in enumerate(data["tracks"],1):
        audio=t["kind"]=="Audio"
        track=otio.schema.Track(name=f"Piste {i}",kind=otio.schema.TrackKind.Audio if audio else otio.schema.TrackKind.Video)
        if t["start"]:
            track.append(otio.schema.Gap(source_range=tr(0,t["start"])))
        clip=otio.schema.Clip(name=t["name"],media_reference=otio.schema.ExternalReference(target_url=Path(pm.resolve_asset(t["asset"])).as_uri()),source_range=tr(0,t["length"]))
        clip.metadata["eboule"]={k:t[k] for k in ("x","y","width","gain")}
        track.append(clip)
        timeline.tracks.append(track)
    target=c.destination("multipiste","otio")
    otio.adapters.write_to_file(timeline,str(target))
    return str(target)
