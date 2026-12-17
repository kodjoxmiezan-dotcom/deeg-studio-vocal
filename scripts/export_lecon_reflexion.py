"""Exporter un parcours approuvé, sans documents sources ni références privées."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import creation as c
import studio_pedagogique as p
import scenarisation_pedagogique as s
import parcours_apprenant as learn
import exercices_pedagogiques as ex
import exercices_complementaires as extra
import projets_montage as pm

def export(key,release,bank,consent):
    if consent is not True:raise ValueError("Confirmez les droits de diffusion des vidéos et contenus pédagogiques.")
    r=s.approved(key);x=learn.load(key,release)
    exercises=ex.load(key,x["bank"])["exercices"]
    if bank:exercises=exercises+extra.load(key,bank)
    data={"title":x["title"],"discipline":x["discipline"],"level":x["level"],"phases":[],"exercices":exercises}
    files=[]
    for v in x["phases"]:
        src=Path(pm.resolve_asset(v["asset"]))
        name=f"videos/phase-{v['phase']}.mp4"
        data["phases"].append({"title":v["title"],"file":name,"illustrated":v["illustrated"],"trace":r["approved"]["phases"][v["phase"]-1]["trace_ecrite"]})
        files.append((src,name,v["asset"].split(".")[0]))
    if sum(v[0].stat().st_size for v in files)>2*1024**3:raise ValueError("Export limité à 2 Gio.")
    encoded=json.dumps(data,ensure_ascii=False,allow_nan=False).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    html=Path(__file__).with_name("lecon_hors_ligne.html").read_text(encoding="utf8").replace("__DATA__",encoded,1)
    dest=c.destination("lecon-interactive","zip")
    try:
        with ZipFile(dest,"w",compression=ZIP_DEFLATED) as z:
            z.writestr("index.html",html)
            z.writestr("LISEZ-MOI.txt","Extrayez intégralement le ZIP puis ouvrez index.html dans votre navigateur. Aucune connexion ni installation requise pour les vidéos et exercices. Le tuteur génératif n'est pas embarqué. Usage pédagogique, non certificatif ; les corrigés sont accessibles dans le fichier. Vérifiez vos droits avant partage.")
            for src,name,digest in files:
                import hashlib
                h=hashlib.sha256()
                with src.open("rb") as inp,z.open(name,"w",force_zip64=True) as out:
                    for chunk in iter(lambda:inp.read(1024*1024),b""):
                        h.update(chunk);out.write(chunk)
                if h.hexdigest()!=digest:raise ValueError("Vidéo modifiée pendant l'export.")
        return str(dest)
    except BaseException:
        dest.unlink(missing_ok=True);raise
