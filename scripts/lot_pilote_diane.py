"""Lot pilote Diane — utiliser exclusivement une référence locale autorisée."""
import argparse
import json
from pathlib import Path
import hashlib
from produire_voix_video_locale import produire

QUESTIONS = [
"Qui est l’auteur de cette citation ?",
"Je pense, donc je suis.",
"L’homme est condamné à être libre.",
"Quelle notion philosophique cette citation illustre-t-elle ?",
"Complétez la citation suivante.",
"Quelle est la signification de cette affirmation ?",
"Dans quelle œuvre trouve-t-on cette citation ?",
"Cheikh Anta Diop, Marcien Towa et Amadou Hampâté Bâ.",
"Quelle proposition traduit le mieux la pensée de l’auteur ?",
"Remettez les mots dans le bon ordre pour reconstituer la citation."
]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--debut", type=float, default=0)
    p.add_argument("--autorisation", action="store_true")
    p.add_argument("--diagnostic", action="store_true")
    a = p.parse_args()
    if not a.diagnostic and not a.autorisation:
        p.error("Autorisation explicite nécessaire.")
    root = Path(__file__).resolve().parents[1] / "sorties-video-local" / "DIANE_FR_085"
    if a.diagnostic:
        print(json.dumps(produire(a.source, root, QUESTIONS[0], a.debut, 85, diagnostic=True), ensure_ascii=False, indent=2))
        return
    root.mkdir(parents=True, exist_ok=True)
    manifest = root / "manifest.json"
    manifest.unlink(missing_ok=True)
    entries = []
    for i, q in enumerate(QUESTIONS, 1):
        ident = f"DIANE_Q{i:03d}"
        folder = root / ident
        report = produire(a.source, folder, q, a.debut, 85, autorisation=True)
        audio = folder / "DEEG_voix_video.mp3"
        target = folder / (ident + ".mp3")
        audio.replace(target)
        entries.append({"id":ident,"texte":q,"audio":str(target.relative_to(root)).replace("\\","/"),"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"duree_secondes":report["duree_synthese_secondes"],"validation":"a_ecouter"})
        print(ident, "généré", flush=True)
    manifest.write_text(json.dumps({"profil":"DIANE_FR_085","vitesse":85,"questions":entries},ensure_ascii=False,indent=2),encoding="utf-8")

if __name__ == "__main__":
    main()
