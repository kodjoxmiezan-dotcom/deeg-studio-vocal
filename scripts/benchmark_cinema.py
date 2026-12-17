"""Benchmark local, sans modèle ni téléchargement. Mesures FFmpeg et historique cinéma."""
import json
import math
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
import creation as c
import comfy_studio as storage
import hybride
import cinema_agents as cinema

def benchmark():
    rows=[]
    with tempfile.TemporaryDirectory(prefix="eboule-bench-") as folder:
        for mode in ("CPU","Automatique GPU"):
            codec,options=hybride.encoding(mode)
            target=Path(folder)/(mode.replace(" ","-")+".mp4")
            started=time.monotonic()
            try:
                subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                    "testsrc2=size=1280x720:rate=25","-t","3","-c:v",codec,*options,
                    "-pix_fmt","yuv420p",str(target)],capture_output=True,check=True,timeout=120)
                elapsed=time.monotonic()-started
                rows.append({"mode":mode,"encodeur":codec,"secondes":round(elapsed,3),
                    "images_par_seconde":round(75/max(elapsed,.001),2),"octets":target.stat().st_size})
            except (OSError,subprocess.SubprocessError) as exc:
                rows.append({"mode":mode,"encodeur":codec,"erreur":type(exc).__name__})
    report={"tests":rows,"date_unix":time.time(),"note":"Encodage synthétique 720p, 3 s. Ne mesure ni les modèles neuronaux ni les effets complexes."}
    storage.write_json(c.OUT.parent/"missions-cinema"/"benchmark-local.json",report)
    return report

def estimate(profile,n,seconds):
    n=int(n);seconds=float(seconds)
    if not 2<=n<=12 or not math.isfinite(seconds) or not 2<=seconds<=120:
        raise ValueError("2 à 12 répliques et durée de 2 à 120 s.")
    observations=[]
    for key in cinema.jobs()[:100]:
        try:
            r=cinema.read(key)
            if r.get("profile")!=profile or r.get("state") not in ("a_valider","valide"):
                continue
            tracks=[x["value"] for k,x in r["stages"].items() if k.startswith("voix-") and x.get("state")=="ok"]
            if len(tracks)!=n or abs(sum(x["frames"]/25 for x in tracks)-seconds)>max(2,seconds*.2):
                continue
            # Stage times do not include idle time between resumptions. Only uninterrupted
            # missions are suitable: waiting intervals otherwise underestimate the compute.
            if r.get("resumptions",0)>0:
                continue
            samples=[x["seconds"] for x in r["stages"].values() if x.get("state")=="ok"]
            if samples and all(math.isfinite(x) and x>=0 for x in samples):
                observations.append(sum(samples))
        except (ValueError,OSError,KeyError,TypeError):
            continue
    return {"profil":profile,"repliques":n,"duree_produit":seconds,"mesures":len(observations),
        "delai_indicatif_secondes":[round(min(observations)*.8,1),round(max(observations)*1.5,1)] if observations else None,
        "mediane_secondes":round(statistics.median(observations),1) if observations else None,
        "note":"Historique local de missions comparables sans reprise ; délai inconnu sans mesure. Les modèles et la charge GPU peuvent changer."}
