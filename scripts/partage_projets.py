"""Archives portables des versions de montage, sans extraction arbitraire."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4
from zipfile import ZipFile, ZIP_STORED, BadZipFile
import projets_montage as p

LIMIT=4*1024**3
MANIFEST=2*1024**2


def keys(manifest):
    if manifest.get("schema")!=1:
        raise ValueError("Version d'archive inconnue.")
    p.checked(manifest["project"])
    p.checked(manifest["version"])
    if not isinstance(manifest["title"],str) or not 1<=len(manifest["title"])<=100:
        raise ValueError("Titre invalide.")
    if not isinstance(manifest["media"],list) or not 1<=len(manifest["media"])<=300:
        raise ValueError("Nombre de médias invalide.")
    if not isinstance(manifest["shots"],list) or not 1<=len(manifest["shots"])<=150:
        raise ValueError("Nombre de plans invalide.")
    if set(manifest["audio"])!={"voice","music","srt"}:
        raise ValueError("Pistes invalides.")
    settings=manifest["settings"]
    if settings["ratio"] not in p.m.FORMATS or not 1<=settings["default"]<=60:
        raise ValueError("Format ou durée invalide.")
    for field,limit in (("vg",150),("mg",100),("cg",150)):
        if not 0<=settings[field]<=limit:
            raise ValueError("Volume invalide.")
    names={m["asset"] for m in manifest["media"]}
    names.update(x for x in manifest["audio"].values() if x)
    if any(not isinstance(n,str) or not p.ASSET.fullmatch(n) or Path(n).suffix not in p.EXT for n in names):
        raise ValueError("Identifiant de média interdit.")
    return names


def export_bundle(key):
    project,version=(key or "").split("/")
    path=p.root()/p.checked(project)/(p.checked(version)+".json")
    raw=path.read_bytes()
    if len(raw)>MANIFEST:
        raise ValueError("Projet trop volumineux.")
    manifest=json.loads(raw)
    if (manifest["project"],manifest["version"])!=(project,version):
        raise ValueError("Projet incohérent.")
    names=keys(manifest)
    sources={n:Path(p.resolve_asset(n)) for n in names}
    if sum(v.stat().st_size for v in sources.values())+len(raw)>LIMIT:
        raise ValueError("Archive limitée à 4 Gio.")
    folder=p.root()/"echanges"
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/("montage-"+uuid4().hex+".zip")
    tmp=target.with_suffix(".part")
    try:
        with ZipFile(tmp,"x",compression=ZIP_STORED,allowZip64=True) as z:
            z.writestr("projet.json",raw)
            for name,source in sorted(sources.items()):
                z.write(source,"medias/"+name)
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    return str(target)


def import_bundle(source):
    source=Path(source or "")
    if not source.is_file() or source.stat().st_size>LIMIT+1024*1024:
        raise ValueError("Archive ZIP absente ou trop grande.")
    p.assets().mkdir(parents=True,exist_ok=True)
    with ZipFile(source) as z:
        entries=z.infolist()
        if len(entries)>304 or len({i.filename for i in entries})!=len(entries):
            raise ValueError("Archive invalide ou entrées dupliquées.")
        if sum(i.file_size for i in entries)>LIMIT:
            raise ValueError("Taille décompressée excessive.")
        info=z.getinfo("projet.json")
        if info.file_size>MANIFEST:
            raise ValueError("Manifeste trop grand.")
        manifest=json.loads(z.read(info))
        names=keys(manifest)
        expected={"projet.json"}|{"medias/"+n for n in names}
        if set(z.namelist())!=expected:
            raise ValueError("Contenu inattendu ou média manquant.")
        # Aucun extract/extractall : seuls les noms contrôlés sont copiés.
        with tempfile.TemporaryDirectory(dir=p.root()) as temp:
            staged=Path(temp)
            for name in names:
                target=staged/name
                h=hashlib.sha256()
                with z.open("medias/"+name) as src,target.open("xb") as out:
                    for chunk in iter(lambda:src.read(1024*1024),b""):
                        h.update(chunk);out.write(chunk)
                if h.hexdigest()!=name.split(".")[0]:
                    raise ValueError("Média corrompu : "+name)
            for name in names:
                dest=p.assets()/name
                if dest.is_symlink():
                    raise ValueError("Média local non autorisé.")
                if not dest.is_file() or p.digest(dest)!=name.split(".")[0]:
                    os.replace(staged/name,dest)
    # Nouvelle copie indépendante, aucune version existante écrasée.
    manifest["project"]=uuid4().hex
    manifest["version"]=uuid4().hex
    manifest["title"]=("Import · "+manifest["title"])[:100]
    from datetime import datetime,timezone
    manifest["date"]=datetime.now(timezone.utc).isoformat()
    folder=p.root()/manifest["project"]
    folder.mkdir(exist_ok=False)
    target=folder/(manifest["version"]+".json")
    try:
        target.write_text(json.dumps(manifest,ensure_ascii=False,allow_nan=False),encoding="utf8")
        key=manifest["project"]+"/"+manifest["version"]
        p.load(key)
    except Exception:
        target.unlink(missing_ok=True)
        folder.rmdir()
        raise
    return key
