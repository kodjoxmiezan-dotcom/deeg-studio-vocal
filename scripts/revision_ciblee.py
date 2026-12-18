"""Révision non destructive d'un intervalle vidéo, sur une base MP4 à 25 i/s.
Le flux audio AAC original est copié et comparé par empreinte des paquets.
"""
import json
import math
import tempfile
from pathlib import Path
from fractions import Fraction
import creation as c
import montage as m
import projets_montage as pm
import cinema_agents as cinema
import conseil_qualite as quality
import comfy_studio as storage

def metadata(p):
    x=json.loads(m.run(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(p)]))
    vs=[s for s in x["streams"] if s["codec_type"]=="video"]
    aud=[s for s in x["streams"] if s["codec_type"]=="audio"]
    if len(vs)!=1 or len(aud)!=1 or aud[0]["codec_name"]!="aac":
        raise ValueError("Base MP4 avec une vidéo et une piste AAC requise.")
    v=vs[0]
    if Fraction(v["avg_frame_rate"])!=25 or Fraction(v["r_frame_rate"])!=25:
        raise ValueError("Ce pilote exige une vidéo à 25 images/s.")
    n=int(v["nb_read_frames"])
    w,h=int(v["width"]),int(v["height"])
    if not 1<=n<=3000 or not 2<=w<=1920 or not 2<=h<=1920 or w%2 or h%2:
        raise ValueError("Dimensions ou durée hors limites.")
    if abs(cinema.probe(p,"video")-n/25)>.04 or abs(cinema.probe(p,"audio")-n/25)>.15:
        raise ValueError("Durées de la base incompatibles.")
    return n,w,h

def audio_hash(p):
    return m.run(["ffmpeg","-nostdin","-v","error","-i",str(p),"-map","0:a:0","-c:a","copy",
                  "-f","hash","-hash","sha256","-"]).strip()

def replace(base,replacement,start,end,consent):
    if consent is not True:raise ValueError("Autorisez cette révision non destructive.")
    src=quality.video_file(base);new=quality.video_file(replacement)
    if src.suffix.lower()!=".mp4":raise ValueError("Base MP4 requise.")
    n,w,h=metadata(src)
    start,end=float(start),float(end)
    if not math.isfinite(start) or not math.isfinite(end):
        raise ValueError("Intervalle invalide.")
    a,b=round(start*25),round(end*25)
    if not 0<=a<b<=n or b-a<1:raise ValueError("Intervalle hors vidéo.")
    length=(b-a)/25
    cinema.check_clip(new,length)
    original_digest=pm.digest(src);replacement_digest=pm.digest(new);track_hash=audio_hash(src)
    out=c.destination("revision-video","mp4")
    try:
        with tempfile.TemporaryDirectory(prefix="eboule-revision-") as tmp:
            folder=Path(tmp);parts=[]
            def segment(source,first,count):
                if count<=0:return
                name=f"part-{len(parts)}.mp4"
                vf=(f"fps=25,trim=start_frame={first}:end_frame={first+count},setpts=PTS-STARTPTS,"
                    f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1")
                m.run(["ffmpeg","-nostdin","-v","error","-i",str(source),"-map","0:v:0","-an",
                       "-vf",vf,"-frames:v",str(count),"-r","25","-fps_mode","cfr","-c:v","libx264","-preset","veryfast","-crf","18",
                       "-pix_fmt","yuv420p",str(folder/name)])
                if abs(cinema.probe(folder/name,"video")-count/25)>.02:raise ValueError("Plan insuffisant.")
                parts.append("file "+name)
            segment(src,0,a);segment(new,0,b-a);segment(src,b,n-b)
            (folder/"list.txt").write_text("\n".join(parts)+"\n",encoding="ascii")
            m.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i","list.txt","-i",str(src),
                   "-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart",str(out)],folder)
        if metadata(out)!=(n,w,h) or audio_hash(out)!=track_hash:
            raise ValueError("La durée, les dimensions ou le flux audio n'ont pas été conservés.")
        if pm.digest(src)!=original_digest or pm.digest(new)!=replacement_digest:
            raise ValueError("Un média a changé pendant la révision.")
        cinema.check_clip(out,n/25)
        report={"base_sha256":original_digest,"replacement_sha256":replacement_digest,"output_sha256":pm.digest(out),
                "start_frame":a,"end_frame_exclusive":b,"start_seconds":a/25,"end_seconds":b/25,
                "frames":n,"audio_packet_hash":track_hash,"audio_packets_preserved":True,
                "note":"Les autres plans sont réencodés, pas copiés bit à bit. Aucun contrôle artistique ni génération automatique."}
        file=c.destination("revision-video","json");storage.write_json(file,report)
        return str(out),report,str(file)
    except BaseException:
        out.unlink(missing_ok=True);raise
