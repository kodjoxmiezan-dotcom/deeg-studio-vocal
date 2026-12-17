"""Créations locales du studio, sans clé ni requête réseau."""
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import math
import subprocess
import tempfile
import wave
from uuid import uuid4

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "sorties-video-local"
MODEL = OUT.parent / ".modeles" / "sd-turbo"
TYPES = {"Audio": {".mp3", ".wav"}, "Images": {".png", ".jpg", ".jpeg", ".webp"},
         "Vidéos": {".mp4"}, "Documents": {".srt", ".txt", ".json", ".otio"}}
PALETTES = {"Lagune": ("#103a41", "#137570", "#64bca4", "#ffb36f"),
            "Crépuscule": ("#30254a", "#704572", "#cf727b", "#ffcd80"),
            "Océan": ("#102857", "#25599a", "#5ab5ce", "#f6d899")}
STYLES = ["Kalimba", "Piano doux", "Électro"]


def destination(category, ext):
    folder = OUT / category
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{category}-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:5]}.{ext}"


def catalogue(kind="Tout", query=""):
    extensions = TYPES.get(kind, set.union(*TYPES.values()))
    result = []
    for path in OUT.rglob("*"):
        if (path.suffix.lower() in extensions and path.is_file()
                and path.resolve().is_relative_to(OUT.resolve())
                and "reference_previsualisation" not in path.name):
            name = path.relative_to(OUT).as_posix()
            if query.casefold().strip() in name.casefold():
                result.append((path.stat().st_mtime, name))
    return [name for _, name in sorted(result, reverse=True)]


def retrouver(name):
    if not name or name not in catalogue():
        return None
    return str(OUT / name)


def composer(style, tempo, bars, seed):
    if style not in STYLES or not 60 <= tempo <= 150 or bars not in (4, 8, 16):
        raise ValueError("Réglages musicaux invalides.")
    rng = np.random.default_rng(int(seed) % 2**32)
    sr, beat = 44100, 60 / tempo
    track = np.zeros(round(sr * beat * bars * 4))
    chords = [(48, 55, 60, 64, 67, 74), (45, 52, 57, 60, 64, 72),
              (41, 48, 57, 60, 65, 69), (43, 50, 55, 59, 62, 69)]
    def note(start, midi, length, gain, lead=False):
        pos = round(start * sr * beat)
        part = track[pos:pos + round(length * sr * beat)]
        t = np.arange(len(part)) / sr
        x = 2 * np.pi * 440 * 2 ** ((midi - 69) / 12) * t
        env = np.minimum(t * 130, 1) * np.minimum(t[::-1] * 12, 1)
        tone = np.sin(x) + .22 * np.sin(2 * x) + .08 * np.sin(3 * x)
        decay = 2.1
        if lead and style == "Kalimba":
            tone += .44 * np.sin(3.98 * x) * np.exp(-10 * t)
            decay = 5
        if lead and style == "Électro":
            tone = np.tanh(1.6 * tone + .5 * np.sin(1.006 * x))
            decay = 3.4
        part += gain * tone * np.exp(-decay * t) * env

    motif = rng.integers(2, 6, 8)
    for bar in range(int(bars)):
        c = chords[bar % 4] if bar != bars - 1 else chords[0]
        start = 4 * bar
        for i, n in enumerate(c[:5]):
            note(start + .045 * i, n, 3.8, .11 if i else .23)
        if bar == bars - 1:
            note(start + .5, 72, 3, .26, True)
            break
        for i in (0, 2, 3, 5, 6, 7):
            if i == 7 and bar % 2 == 0:
                continue
            n = c[motif[(i + bar % 2) % 8]] + 12
            note(start + i * .5, n, 1.3, rng.uniform(.12, .2), True)
        note(start + 2, c[1] - 12, 1.6, .17)
        if style == "Électro":
            for j in range(4):
                p = round((start + j) * beat * sr)
                t = np.arange(int(.28 * sr)) / sr
                track[p:p+len(t)] += .28 * np.sin(2*np.pi*(48*t + 2*(1-np.exp(-44*t)))) * np.exp(-15*t)
                p += int(beat * .5 * sr)
                track[p:p+len(t)] += .04 * rng.normal(size=len(t)) * np.exp(-50*t)
    delay = int(.375 * beat * sr)
    track[delay:] += .17 * track[:-delay]
    track[-sr:] *= np.linspace(1, 0, sr)
    path = destination("musique", "wav")
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, sr, 0, "NONE", ""))
        f.writeframes((track * (28500 / max(np.abs(track).max(), .01))).astype("<i2").tobytes())
    return str(path)


def police(size):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def affiche(title, palette, ratio):
    title = " ".join(title.split())
    if not title or len(title) > 80:
        raise ValueError("Saisissez un titre de 1 à 80 caractères.")
    w, h = {"Carré": (1080,1080), "Paysage": (1600,900), "Portrait": (900,1600)}[ratio]
    ink, mid, pale, sun = PALETTES[palette]
    art = Image.new("RGB", (w,h), ink)
    d = ImageDraw.Draw(art)
    r = min(w,h) * .18
    x, y = .72*w, .655*h
    d.ellipse((x-r,y-r,x+r,y+r), fill=sun)
    for i, color in enumerate((pale,mid,ink)):
        ridge = [(u, h*(.69+i*.12+.055*math.sin(5*u/w+i*2)+.016*math.cos(13*u/w))) for u in range(w)]
        d.polygon(ridge+[(w,h),(0,h)],fill=color)
    d.rectangle((w*.08,h*.075,w*.18,h*.086), fill=sun)
    for size in range(int(min(w,h)*.105), 14, -2):
        font = police(size)
        rows = [""]
        for word in title.split():
            trial = (rows[-1]+" "+word).strip()
            if font.getlength(trial) <= .84*w:
                rows[-1] = trial
            else:
                rows.append(word)
        if max(map(font.getlength, rows)) <= .84*w and len(rows)*size*1.2 < .35*h:
            break
    else:
        raise ValueError("Découpez les mots trop longs.")
    for i, row in enumerate(rows):
        d.text((.08*w,.145*h+i*size*1.2), row, font=font, fill="#fff9ee", anchor="lt")
    path = destination("affiches","png")
    art.save(path)
    return str(path)


@lru_cache(maxsize=1)
def pipeline(device="cpu"):
    import torch
    from diffusers import StableDiffusionPipeline
    return StableDiffusionPipeline.from_pretrained(
        str(MODEL), variant="fp16", local_files_only=True, use_safetensors=True,
        torch_dtype=torch.float16 if device.startswith("cuda") else torch.float32).to(device)


def generate_image(prompt, seed, mode="Automatique local"):
    if not prompt.strip():
        raise ValueError("Décrivez une image.")
    if not (MODEL / "model_index.json").is_file():
        raise ValueError("SD-Turbo absent. Le mode affiche reste disponible hors ligne.")
    import torch
    from hybride import choose_device
    device = choose_device(mode)
    result = pipeline(device)(prompt.strip(), num_inference_steps=1, guidance_scale=0.,
                        generator=torch.Generator().manual_seed(int(seed)))
    if result.nsfw_content_detected and result.nsfw_content_detected[0]:
        raise ValueError("Image non disponible.")
    return result.images[0]


def illustrer(prompt, seed, mode="Automatique local", consent=False):
    if mode == "Serveur GPU distant":
        import serveur_hybride
        image = serveur_hybride.image(prompt, seed, consent)
    else:
        image = generate_image(prompt, seed, mode)
    path = destination("images", "png")
    image.save(path)
    return str(path)


def visage(phase, level, palette):
    ink, mid, pale, sun = PALETTES[palette]
    frame = Image.new("RGB",(512,512),ink)
    d = ImageDraw.Draw(frame)
    d.ellipse((58,42,454,438),fill=mid)
    d.ellipse((85,365,427,720),fill=pale)
    d.rounded_rectangle((208,308,304,411),radius=45,fill="#99512e")
    y = int(4*math.sin(phase*3)+level*5)
    hair = "#201927"
    skin = "#c77a4d"
    for x in (146,366):
        d.ellipse((x-24,212+y,x+24,274+y),fill=skin)
    d.rounded_rectangle((139,88+y,373,370+y),radius=110,fill=skin)
    for i in range(9):
        x = 149+i*26
        z = 114+y+int(38*((i-4)/4)**2)
        d.ellipse((x-34,z-42,x+39,z+32),fill=hair)
    blink = phase % 3.3 > 3.12
    for x in (205,307):
        d.arc((x-26,181+y,x+25,212+y),192,340,fill=hair,width=6)
        if blink:
            d.line((x-12,235+y,x+12,235+y),fill=hair,width=5)
        else:
            d.ellipse((x-10,221+y,x+10,245+y),fill=hair)
            d.ellipse((x-4,224+y,x+1,229+y),fill="white")
        d.ellipse((x-40,194+y,x+40,271+y),outline=ink,width=6)
    d.line((245,226+y,267,226+y),fill=ink,width=6)
    d.arc((244,252+y,268,275+y),25,155,fill="#884027",width=4)
    a = 4+int(level*18)
    d.ellipse((224,307+y-a,288,307+y+a), fill="#522130")
    if a > 9:
        d.rounded_rectangle((237,310+y,275,304+y+a),radius=5,fill="#f38983")
    d.rounded_rectangle((234,440,278,489),radius=18,fill=sun)
    return frame


def animer(audio, palette):
    if not audio or not Path(audio).is_file():
        raise ValueError("Choisissez un enregistrement audio.")
    fps, rate = 20, 16000
    with tempfile.TemporaryDirectory() as temp:
        wav = Path(temp)/"source.wav"
        cmd = ["ffmpeg","-nostdin","-v","error"]
        subprocess.run(cmd+["-protocol_whitelist","file,pipe","-i",audio,"-vn","-t","60","-ar",str(rate),"-ac","1",str(wav)],
                       check=True, timeout=90)
        with wave.open(str(wav),"rb") as src:
            samples = np.frombuffer(src.readframes(src.getnframes()),dtype="<i2").astype(float)
        if len(samples) < rate//fps:
            raise ValueError("Enregistrement trop court.")
        levels = np.sqrt(np.mean(np.pad(samples,(0,(-len(samples))%(rate//fps))).reshape(-1,rate//fps)**2,axis=1))
        levels = np.minimum(levels/max(np.percentile(levels,95),250),1)
        target = destination("avatars","mp4")
        part = target.with_suffix(".tmp")
        try:
            with subprocess.Popen(cmd+["-f","rawvideo","-pix_fmt","rgb24","-s","512x512","-r",str(fps),
                "-i","pipe:0","-i",str(wav),"-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast",
                "-c:a","aac","-shortest","-movflags","+faststart","-f","mp4",str(part)], stdin=subprocess.PIPE) as proc:
                for i, level in enumerate(levels):
                    proc.stdin.write(visage(i/fps,level,palette).tobytes())
            if proc.returncode:
                raise ValueError("Encodage interrompu.")
            part.replace(target)
        finally:
            part.unlink(missing_ok=True)
        return str(target)
