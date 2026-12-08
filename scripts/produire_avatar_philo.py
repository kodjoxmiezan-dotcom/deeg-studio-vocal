"""Production unitaire des interventions PHILO CHALLENGE, profil validé le 08/12/2026."""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from cloner_voix import passages

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "narrations/philo_challenge_avatar.json"
OUT = ROOT / "sorties-philo-avatar"

def load_bank(path=BANK):
    bank = json.loads(path.read_text(encoding="utf-8"))
    items = bank["items"]
    expected = [f"AV{i:02d}" for i in range(1, 41)]
    if [x["id"] for x in items] != expected:
        raise ValueError("Les 40 identifiants AV01-AV40 doivent être présents dans l'ordre.")
    if bank["langue"] != "fr" or bank["vitesse"] != 100:
        raise ValueError("Profil vocal non conforme.")
    for item in items:
        ident = item["id"]
        if not item["texte"].strip() or len(item["texte"]) > 180:
            raise ValueError("Réplique invalide : " + ident)
        if item["mp3"] != ident + ".mp3" or item["wav"] != ident + ".wav":
            raise ValueError("Nom de média invalide.")
    return bank

def run(args):
    subprocess.run(args, check=True)

def probe(path):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))
    streams = [x for x in info["streams"] if x["codec_type"] == "audio"]
    duration = float(info["format"]["duration"])
    if len(streams) != 1 or streams[0]["channels"] != 1 or not math.isfinite(duration) or duration <= 0:
        raise ValueError("Audio non conforme : " + path.name)
    if int(streams[0]["sample_rate"]) != 48000:
        raise ValueError("Fréquence non conforme : " + path.name)
    return {"duree_secondes": round(duration, 3), "octets": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

def main():
    bank = load_bank()
    if os.getenv("PHILO_VALIDATION_SEULE") == "1":
        print("Conducteur : 40 répliques validées structurellement.")
        return
    ref = Path(os.environ["DEEG_REFERENCE_PATH"]).resolve()
    if not ref.is_file():
        raise FileNotFoundError("Référence privée absente.")
    OUT.mkdir(exist_ok=True)
    import torch
    import torchaudio
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxMultilingualTTS.from_pretrained(device=device, t3_model="v3")
    results = []
    for item in bank["items"]:
        ident = item["id"]
        print("Génération", ident, flush=True)
        # Réinitialisation des conditionnements pour chaque intervention.
        model.prepare_conditionals(str(ref), exaggeration=0.32)
        parts = passages(item["texte"])
        audio = []
        with torch.inference_mode():
            for index, part in enumerate(parts):
                tensor = model.generate(part, language_id="fr", exaggeration=0.32,
                                        cfg_weight=0.35, temperature=0.7).flatten().cpu()
                if tensor.numel() == 0 or not torch.isfinite(tensor).all() or tensor.abs().max() == 0:
                    raise ValueError("Signal invalide : " + ident)
                audio.append(tensor)
                if index < len(parts) - 1:
                    audio.append(torch.zeros(round(model.sr * 0.32), dtype=tensor.dtype))
        raw = OUT / (ident + "_brut.wav")
        wav = OUT / item["wav"]
        mp3 = OUT / item["mp3"]
        torchaudio.save(str(raw), torch.cat(audio).unsqueeze(0), model.sr)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw),
             "-filter:a", "atempo=1.000", "-ar", "48000", "-ac", "1", str(wav)])
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
             "-codec:a", "libmp3lame", "-q:a", "3", str(mp3)])
        raw.unlink()
        wm, mm = probe(wav), probe(mp3)
        if abs(wm["duree_secondes"] - mm["duree_secondes"]) > 0.1:
            raise ValueError("Durées incohérentes : " + ident)
        results.append({**item, "controle_wav": wm, "controle_mp3": mm})
    expected = {x[k] for x in bank["items"] for k in ("wav", "mp3")}
    if {p.name for p in OUT.iterdir() if p.is_file()} != expected:
        raise ValueError("Le dossier de sortie doit contenir exactement les 80 médias attendus.")
    report = {**bank, "moteur": "Chatterbox Multilingual V3", "dispositif": device,
              "reglages": {"exaggeration": 0.32, "cfg_weight": 0.35, "temperature": 0.7},
              "controle_ecoute": "A_VALIDER", "items": results}
    (OUT / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("40 interventions MP3 et WAV ; contrôle technique effectué.")

if __name__ == "__main__":
    main()
