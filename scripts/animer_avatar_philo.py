"""Préparer des clips d'avatar PHILO avec SadTalker déjà installé.
Le portrait et les audios restent dans l'environnement d'exécution choisi.
Aucun service de génération payant ni téléversement automatique.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

PILOT = ("AV01", "AV11", "AV19")
ALLOWED = {f"AV{i:02d}" for i in range(1, 41)}

# Hypotheses de reglage a controler a l'image, sans garantie de sourire.
EXPRESSIVE = {"AV01": 1.20, "AV11": 1.15, "AV19": 1.35}
def animation_options(ident, style):
    options = ["--preprocess", "full", "--size", "512", "--batch_size", "1"]
    if style == "stable":
        return options + ["--still"], {"expression_scale": 1.0, "still": True}
    if style != "expressif" or ident not in EXPRESSIVE:
        raise ValueError("Le mode expressif est reserve aux trois pilotes.")
    scale = EXPRESSIVE[ident]
    return options + ["--expression_scale", str(scale)], {
        "expression_scale": scale, "still": False
    }

def selection(value):
    ids = tuple(value.split(","))
    if not ids or len(set(ids)) != len(ids) or not set(ids) <= ALLOWED:
        raise ValueError("Identifiants invalides ou dupliqués.")
    return ids

def run(*args, cwd=None):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)

def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))

def load_audio(archive, ids, dest):
    with zipfile.ZipFile(archive) as z:
        entries = {}
        for item in z.infolist():
            name = Path(item.filename).name
            if name == "manifest.json" or name in {i + ".wav" for i in ids}:
                if name in entries or item.file_size > 50_000_000:
                    raise ValueError("Archive ambiguë ou fichier trop volumineux.")
                entries[name] = item
        manifest = json.loads(z.read(entries["manifest.json"]))
        if manifest["profil"] != "EBOULE_PHILO_CHALLENGE":
            raise ValueError("Profil vocal inattendu.")
        by_id = {x["id"]: x for x in manifest["items"]}
        if set(by_id) != ALLOWED:
            raise ValueError("Banque vocale incomplète.")
        result = []
        for ident in ids:
            item = by_id[ident]
            data = z.read(entries[ident + ".wav"])
            if hashlib.sha256(data).hexdigest() != item["controle_wav"]["sha256"]:
                raise ValueError("Empreinte audio invalide : " + ident)
            path = dest / (ident + ".wav")
            path.write_bytes(data)
            result.append((item, path))
        return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--portrait", required=True, type=Path)
    p.add_argument("--audio-zip", required=True, type=Path)
    p.add_argument("--sadtalker", required=True, type=Path)
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--ids", default=",".join(PILOT))
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--style", choices=("stable", "expressif"), default="stable")
    args = p.parse_args()
    ids = selection(args.ids)
    for ident in ids:
        animation_options(ident, args.style)
    portrait, root, output = (x.resolve() for x in (args.portrait, args.sadtalker, args.output))
    if not portrait.is_file() or not (root / "inference.py").is_file():
        raise FileNotFoundError("Portrait ou installation SadTalker introuvable.")
    output.mkdir(parents=True, exist_ok=True)
    if (output / "manifest_video.json").exists() or any((output / (i + ".mp4")).exists() for i in ids):
        raise FileExistsError("Choisir un nouveau dossier pour préserver les essais précédents.")
    results = []
    with tempfile.TemporaryDirectory(prefix="philo_avatar_") as tmp:
        tmp = Path(tmp)
        for item, wav in load_audio(args.audio_zip, ids, tmp):
            ident = item["id"]
            target = tmp / ident
            target.mkdir()
            options, settings = animation_options(ident, args.style)
            run(args.python, root / "inference.py", "--source_image", portrait,
                "--driven_audio", wav, "--result_dir", target, *options, cwd=root)
            candidates = sorted(target.glob("*.mp4"))
            if len(candidates) != 1:
                raise RuntimeError("SadTalker doit produire un MP4 final unique : " + ident)
            clip = output / (ident + ".mp4")
            # Conserver le WAV validé comme piste audio, sans musique ni sous-titres.
            run("ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-i", candidates[0],
                "-i", wav, "-map", "0:v:0", "-map", "1:a:0",
                "-vf", "scale=720:720:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", clip)
            info = probe(clip)
            streams = info["streams"]
            if len([s for s in streams if s["codec_type"] == "video"]) != 1 or len([s for s in streams if s["codec_type"] == "audio"]) != 1:
                raise ValueError("Flux vidéo/audio invalides : " + ident)
            duration = float(info["format"]["duration"])
            if abs(duration - item["controle_wav"]["duree_secondes"]) > 0.35:
                raise ValueError("Écart de durée à examiner : " + ident)
            results.append({"id": ident, "texte": item["texte"], "expression_attendue": item["expression"],
                            "video": clip.name, "duree_secondes": round(duration, 3),
                            "octets": clip.stat().st_size, "sha256": hashlib.sha256(clip.read_bytes()).hexdigest(),
                            "reglages_animation": settings, "validation_visuelle": "A_VALIDER"})
    (output / "manifest_video.json").write_text(json.dumps({
        "profil": "EBOULE_PHILO_CHALLENGE", "moteur": "SadTalker",
        "portrait_sha256": hashlib.sha256(portrait.read_bytes()).hexdigest(),
        "mode": "pilote" if ids == PILOT else "selection",
        "style": args.style,
        "items": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
