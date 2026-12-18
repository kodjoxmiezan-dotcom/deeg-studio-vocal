"""Recette de mise en service : inventaire de preuves, sans fausse qualification."""
import json
from pathlib import Path
import creation as c
import assistant_moteurs as engine
import projets_montage as pm
import comfy_studio as storage

REQUIRED={
 "ffmpeg":"Montage et export",
 "ollama":"Scénario local",
 "sd":"Image locale",
 "chatterbox":"Narration locale",
 "piper":"Voix synthétique Piper (CPU)",
 "whisper":"Transcription Faster-Whisper (CPU)",
 "demucs":"Séparation HTDemucs",
 "seed":"Conversion vocale Seed-VC",
 "ace":"Composition ACE Music",
 "ace_step":"Composition ACE-Step",
 "wan":"Danse Wan-Dancer (profil déclaré)",
 "infinite":"Dialogue InfiniteTalk (profil déclaré)",
}
PENDING=["Conversion chantée avec référence personnelle",
         "Validation de la synchronisation et du rythme","Continuité artistique et culturelle",
         "Essai physique de pilotage mobile"]

def inspect_artifact(kind,report_path,artifact):
    if kind not in REQUIRED:raise ValueError("Essai inconnu.")
    p=Path(report_path);a=Path(artifact).resolve(strict=True)
    if not p.is_file() or p.stat().st_size>1024*1024 or not a.is_file() or a.stat().st_size>256*1024**2:
        raise ValueError("Fichiers de preuve non conformes.")
    x=json.loads(p.read_text(encoding="utf8"))
    if x.get("moteur")!=kind or x.get("etat")!="sortie_produite":
        raise ValueError("Le rapport ne confirme pas cet essai.")
    if x.get("sha256")!=pm.digest(a) or x.get("octets")!=a.stat().st_size:
        raise ValueError("Le fichier ne correspond pas à l'empreinte du rapport.")
    return {"moteur":kind,"etat":"preuve_fichier_coherente","sha256":x["sha256"],
            "secondes":x.get("secondes"),"note":"Rapport et fichier concordants ; provenance matérielle et qualité artistique non certifiées."}

def evaluate(consent,*pairs):
    if consent is not True:raise ValueError("Autorisez la vérification locale des preuves.")
    if len(pairs)!=2*len(REQUIRED):raise ValueError("Sélection de preuves invalide.")
    rows=[]
    for i,(kind,label) in enumerate(REQUIRED.items()):
        report,media=pairs[2*i:2*i+2]
        item={"moteur":kind,"test":label,"etat":"a_realiser"}
        if report and media:
            try:item.update(inspect_artifact(kind,report,media))
            except (ValueError,OSError,TypeError,KeyError) as exc:item.update(etat="non_confirme",motif=str(exc)[:200])
        elif report or media:item.update(etat="non_confirme",motif="Rapport et échantillon requis ensemble.")
        rows.append(item)
    result={"preuves":rows,"preuves_coherentes":sum(r["etat"]=="preuve_fichier_coherente" for r in rows),
        "autres_essais_a_qualifier":PENDING,"etat":"recette_generale_non_homologuee",
        "note":"Aucun modèle n'est exécuté par cette vérification. Les rapports sont déclaratifs ; écouter et visionner les sorties sur le poste réel."}
    out=c.destination("recette-studio","json");storage.write_json(out,result)
    return result,str(out)
