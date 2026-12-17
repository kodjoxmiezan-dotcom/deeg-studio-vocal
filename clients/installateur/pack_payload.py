"""Construire un paquet de code autorisé, sans .git, secrets, médias ou modèles."""
from pathlib import Path
import hashlib
import json
from zipfile import ZipFile, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/"studio-payload.zip"
def build(out=OUT,legacy=True):
    paths={}
    for folder in ("scripts","profils_vocaux"):
        for p in (ROOT/folder).rglob("*"):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in {".py",".js",".css",".html",".json",".webmanifest"} and "__pycache__" not in p.parts:
                paths[p.relative_to(ROOT).as_posix()]=p
    for pattern in ("requirements-*.txt","GUIDE_*.md","README.md","SUIVI_HYBRIDE.md","ARCHITECTURE_AGENTS.md","INTEGRATIONS_AUDIOVISUEL.md"):
        for p in ROOT.glob(pattern):paths[p.name]=p
    for name in ("podcasts/exemple_dialogue.txt","podcasts/exemple_source.txt"):
        paths[name]=ROOT/name
    if legacy:
        for name in ("preparer_studio.cmd","lancer_studio.cmd"):
            paths[name]=ROOT/"clients/installateur"/name
    manifest={}
    with ZipFile(out,"w",ZIP_DEFLATED) as z:
        for name,p in sorted(paths.items()):
            data=p.read_bytes();manifest[name]=hashlib.sha256(data).hexdigest();z.writestr(name,data)
        z.writestr("INSTALL_MANIFEST.json",json.dumps(manifest,sort_keys=True))
    return manifest
if __name__=="__main__":
    import sys
    build(legacy="--graphique" not in sys.argv)
