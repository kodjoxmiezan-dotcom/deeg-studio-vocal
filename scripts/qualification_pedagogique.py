"""Qualification humaine documentée d'une phase : preuves et réserves explicites."""
import json
import math
from pathlib import Path
import creation as c
import scenarisation_pedagogique as s
import cinema_agents as cinema
import projets_montage as pm
import comfy_studio as storage

CRITERIA=("Fidélité au cours et aux réponses attendues","Questionnement et temps de recherche",
          "Lisibilité des traces et des consignes","Qualité du son et intelligibilité",
          "Continuité des personnages et du décor","Gestes et synchronisation labiale")
STATES=("Conforme","À corriger","Non observable")

def review(key,storyboard,film,report,observations,checks,consent):
    if consent is not True:raise ValueError("Le visionnage et l'examen effectifs doivent être confirmés.")
    x=s.read_storyboard(key,storyboard)
    src=Path(report).resolve(strict=True);v=Path(film).resolve(strict=True)
    if src.stat().st_size>1024*1024 or v.suffix.lower()!=".mp4" or not 0<v.stat().st_size<=256*1024**2:
        raise ValueError("Vidéo ou rapport non conforme.")
    y=json.loads(src.read_text(encoding="utf8"))
    if y.get("project")!=key or y.get("fiche_sha256")!=x["fiche_sha256"] or y.get("storyboard_sha256")!=pm.digest(storyboard) or y.get("output_sha256")!=pm.digest(v) or y.get("state")!="a_valider":
        raise ValueError("La vidéo ne correspond pas à ce rapport de montage.")
    phase=y.get("phase");shots=[shot for shot in x["shots"] if shot["phase"]==phase]
    if not shots or [z["id"] for z in y["plans"]]!=[z["id"] for z in shots]:raise ValueError("Plans de phase incomplets.")
    duration=float(y["seconds"])
    if not math.isfinite(duration) or not 0<duration<=300:raise ValueError("Durée invalide.")
    cinema.check_clip(v,duration)
    if abs(cinema.probe(v,"video")-duration)>.15 or abs(cinema.probe(v,"audio")-duration)>.3:raise ValueError("Durées non conformes.")
    if len(checks)!=len(CRITERIA) or any(z not in STATES for z in checks):raise ValueError("Renseignez chaque critère.")
    if not isinstance(observations,str) or len(observations)>4000:raise ValueError("Observations trop longues.")
    if any(z!="Conforme" for z in checks) and not observations.strip():raise ValueError("Précisez les réserves et corrections attendues.")
    illustrated=any(z["mode"]=="tableau_illustre" for z in y["plans"])
    state="avis_operateur_favorable" if all(z=="Conforme" for z in checks) and not illustrated else "support_illustre_a_distinguer" if all(z=="Conforme" for z in checks) else "revision_ou_reserves"
    result={"project":key,"phase":phase,"fiche_sha256":x["fiche_sha256"],"video_sha256":y["output_sha256"],"report_sha256":pm.digest(src),
            "illustrated":illustrated,"state":state,"criteria":dict(zip(CRITERIA,checks)),"observations":observations,
            "note":"Avis déclaré de l'opérateur ; ni homologation institutionnelle ni mesure automatique des gestes et des lèvres."}
    out=c.destination("qualification-pedagogique","json");storage.write_json(out,result)
    return result,str(out)
