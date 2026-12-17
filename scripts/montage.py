"""Montage local par images fixes, pistes audio et fichier SubRip."""
from pathlib import Path
import json
import math
import re
import subprocess
import tempfile

from PIL import Image, ImageOps, ImageFilter, ImageEnhance

import creation as c
import regie
import hybride

FORMATS = {"Paysage 16:9": (1280, 720), "Portrait 9:16": (720, 1280), "Carré 1:1": (1080, 1080)}
FPS = 25
TIME = re.compile(r"(\d{1,2}):([0-5]\d):([0-5]\d)[,.](\d{3})")


def run(args, cwd=None):
    try:
        return subprocess.run(args, cwd=cwd, check=True, capture_output=True,
                              timeout=3600, encoding="utf8", errors="replace").stdout
    except FileNotFoundError:
        raise ValueError("FFmpeg et FFprobe sont requis pour le montage.") from None
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        detail = (exc.stderr or "") if isinstance(exc, subprocess.CalledProcessError) else ""
        raise ValueError("Échec du traitement multimédia. " + detail[-350:]) from None


def duration(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                           "-select_streams", "a:0", "-show_entries", "stream=index:format=duration",
                           "-of", "json", str(path)]))
    if not data.get("streams") or not data.get("format", {}).get("duration"):
        raise ValueError("Le fichier choisi ne contient pas de piste audio lisible.")
    seconds = float(data["format"]["duration"])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Durée audio invalide.")
    return seconds


def seconds(stamp):
    m = TIME.fullmatch(stamp)
    if not m:
        raise ValueError("Horodatage SRT attendu au format 00:00:01,500.")
    h, minute, s, ms = map(int, m.groups())
    return h*3600 + minute*60 + s + ms/1000


def captions(path):
    if not path:
        return "", 0
    raw = Path(path).read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError("Fichier SRT trop volumineux.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    result, last = [], 0
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines.pop(0)
        if len(lines) < 2 or lines[0].count("-->") != 1:
            raise ValueError("Bloc SRT invalide. Vérifiez les horaires et les lignes vides.")
        a, b = [x.strip().replace(".", ",") for x in lines[0].split("-->")]
        end = seconds(b)
        if end <= seconds(a):
            raise ValueError("La fin du sous-titre doit suivre son début.")
        last = max(last, end)
        result.append(f"{len(result)+1}\n{a} --> {b}\n" + "\n".join(lines[1:]))
    return "\n\n".join(result) + "\n", last


def timeline(images, order, lengths, default, voice_length, sub_end):
    if not images:
        raise ValueError("Ajoutez au moins une image.")
    try:
        indices = [int(i)-1 for i in order.split()] if order.strip() else list(range(len(images)))
        durations = [float(n.replace(",", ".")) for n in lengths.split()]
    except ValueError:
        raise ValueError("Séparez les numéros et les durées par des espaces.") from None
    if len(indices) > 150 or any(i < 0 or i >= len(images) for i in indices):
        raise ValueError("Vérifiez les numéros des images (150 plans maximum).")
    if durations and len(indices) != len(durations):
        raise ValueError("Indiquez une durée par plan ou laissez toutes les durées vides.")
    if not durations:
        total = max(voice_length or default * len(indices), sub_end)
        durations = [total / len(indices)] * len(indices)
    if any(not math.isfinite(n) or n < 1/FPS for n in durations):
        raise ValueError("Chaque image doit durer au moins 0,04 s.")
    if sum(durations) > 3600.001:
        raise ValueError("Limite de cet atelier : une heure par export.")
    end = 0
    frames = []
    for n in durations:
        end += n
        frames.append(round(end*FPS) - sum(frames))
    # Le dernier plan reste à l’écran pour ne jamais couper la voix ou le SRT.
    frames[-1] += max(0, math.ceil(max(voice_length, sub_end)*FPS) - sum(frames))
    if sum(frames) > 3600*FPS:
        raise ValueError("La narration ou le SRT dépasse une heure.")
    return [(images[i], n) for i, n in zip(indices, frames)]


def prepare(path, size, target):
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGBA")
    solid = Image.new("RGB", image.size, "#102f30")
    solid.paste(image, mask=image.getchannel("A"))
    bg = ImageOps.fit(solid, size).filter(ImageFilter.GaussianBlur(26))
    bg = ImageEnhance.Brightness(bg).enhance(.55)
    fg = ImageOps.contain(solid, size, Image.Resampling.LANCZOS)
    bg.paste(fg, ((size[0]-fg.width)//2, (size[1]-fg.height)//2))
    bg.save(target)


def export(images, voice=None, music=None, srt=None, order="", lengths="", default=4,
           ratio="Paysage 16:9", voice_gain=100, music_gain=18, *, frise=None, clip_gain=100, encoding_mode="CPU"):
    voice = str(Path(voice).resolve()) if voice else None
    music = str(Path(music).resolve()) if music else None
    if not 0 <= voice_gain <= 150 or not 0 <= music_gain <= 100 or ratio not in FORMATS:
        raise ValueError("Format ou niveau audio hors limites.")
    text, sub_end = captions(srt)
    if music:
        duration(music)
    voice_length = duration(voice) if voice else 0
    if frise:
        if not 0 <= clip_gain <= 150:
            raise ValueError("Volume des clips invalide.")
        plan, total, extra = regie.plan_for(images, frise, max(sub_end,voice_length))
    else:
        plan = timeline(images, order, lengths, default, voice_length, sub_end)
        total = sum(count for _, count in plan) / FPS
    target = c.destination("montages", "mp4")
    cache = target.parent.parent.parent / ".cache-studio"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        folder = Path(tmp)
        args = ["ffmpeg","-nostdin","-v","error","-filter_complex_threads","2"]
        filters, channels, first = [], [], 1
        if frise:
            sources, filters, video = regie.graph(plan, FORMATS[ratio], extra, folder, prepare, clip_gain)
            args.extend(sources)
            channels.append("[original]")
            first = len(plan)
        else:
            entries = ["ffconcat version 1.0"]
            for i, (path, count) in enumerate(plan):
                filename = f"plan{i}.png"
                prepare(path, FORMATS[ratio], folder / filename)
                entries.extend([f"file {filename}", f"duration {count/FPS:.3f}"])
            entries.append(f"file {filename}")
            (folder/"plans.txt").write_text("\n".join(entries)+"\n",encoding="ascii")
            args.extend(["-f", "concat", "-safe", "1", "-i", "plans.txt"])
            video = f"[0:v]fps={FPS},setsar=1"
        if text:
            (folder/"titres.srt").write_text(text, encoding="utf8")
            font_size = 14 if ratio == "Portrait 9:16" else 17
            video += (",subtitles=titres.srt:force_style='FontName=Arial,FontSize="
                      f"{font_size},Bold=1,Outline=1.5,Shadow=0,MarginV=23,Alignment=2'")
        filters.append(video + ",format=yuv420p[v]")
        for path, gain, loop in ((voice, voice_gain, False), (music, music_gain, True)):
            if not path:
                continue
            if loop:
                args += ["-stream_loop","-1"]
            args += ["-protocol_whitelist","file,pipe","-i",path]
            idx = first
            first += 1
            suffix = f"[a{idx}]"
            chain = (f"[{idx}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
                     f"apad,atrim=duration={total},asetpts=PTS-STARTPTS,volume={gain/100:.4f}")
            if loop:
                fade = min(1.2, total/3)
                chain += f",afade=t=in:d={min(.3,fade)},afade=t=out:st={total-fade}:d={fade}"
            filters.append(chain + suffix)
            channels.append(suffix)
        if not channels:
            filters.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={total}[out]")
        else:
            filters.append("".join(channels) + f"amix=inputs={len(channels)}:normalize=0,"
                           "alimiter=limit=0.95:level=false:latency=true[out]")
        (folder/"filters.txt").write_text(";".join(filters), encoding="utf8")
        args += ["-filter_complex_script", "filters.txt", "-map", "[v]", "-map", "[out]"]
        encoder, options = hybride.encoding(encoding_mode)
        def encode(name, opts):
            run(args + ["-y", "-c:v", name, *opts, "-c:a", "aac",
                        "-b:a", "192k", "-t", str(total), "-movflags", "+faststart",
                        "export.part.mp4"], folder)
        try:
            encode(encoder, options)
        except ValueError:
            if encoder == "libx264":
                raise
            encoder, options = hybride.encoding("CPU")
            encode(encoder, options)
        (folder/"export.part.mp4").replace(target)
    return str(target), f"{len(plan)} plan(s) · {total:.2f} s · {ratio} · {encoder} · enregistré dans Mes créations."
