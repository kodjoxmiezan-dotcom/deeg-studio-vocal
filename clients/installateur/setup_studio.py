"""Installateur du socle, sans écrasement de Codex ni des données privées."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile
from zipfile import ZipFile

MAX=40*1024*1024

def payload():
    return Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))/"studio-payload.zip"

def install(source,destination):
    dest=Path(destination).resolve()
    if dest.exists() or dest.is_symlink():
        raise ValueError("Choisissez un nouveau dossier : aucune installation existante ne sera remplacée.")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".eboule-install-") as tmp:
        staged=Path(tmp)/"studio";staged.mkdir()
        with ZipFile(source) as z:
            entries=z.infolist()
            if len(entries)>500 or len({x.filename for x in entries})!=len(entries) or sum(x.file_size for x in entries)>MAX:
                raise ValueError("Archive invalide.")
            manifest=json.loads(z.read("INSTALL_MANIFEST.json"))
            if set(manifest)!={x.filename for x in entries}-{ "INSTALL_MANIFEST.json" }:
                raise ValueError("Manifeste incomplet.")
            for name,digest in manifest.items():
                p=PurePosixPath(name)
                if p.is_absolute() or any(x in ("..",".","") for x in name.split("/")) or "\\" in name or ":" in name:
                    raise ValueError("Chemin interdit.")
                data=z.read(name)
                if hashlib.sha256(data).hexdigest()!=digest:
                    raise ValueError("Intégrité non conforme.")
                target=staged.joinpath(*p.parts)
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
        if not (staged/"scripts/interface_studio.py").is_file():
            raise ValueError("Socle absent.")
        # Windows rename refuses to overwrite an existing destination.
        if dest.exists():raise ValueError("Le dossier existe déjà.")
        os.rename(staged,dest)
    return dest

def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    app=tk.Tk();app.title("Éboulé Studio — Installation pilote");app.geometry("620x340");app.minsize(400,300)
    frame=ttk.Frame(app,padding=20);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="ÉBOULÉ STUDIO",font=("Arial",24,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Installer le socle local complet (ateliers et agents). Python 3.11 et FFmpeg requis ; modèles IA à installer séparément. Les projets et voix existants ne sont jamais copiés ni écrasés.",wraplength=560).pack(anchor="w",pady=10)
    base=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"EbouleStudio"/"pilote-06D"
    dest=tk.StringVar(value=str(base));ttk.Entry(frame,textvariable=dest).pack(fill="x")
    def choose():
        p=filedialog.askdirectory(title="Choisir le dossier parent")
        if p:dest.set(str(Path(p)/"EbouleStudio-pilote-06D"))
    ttk.Button(frame,text="Choisir un autre emplacement",command=choose).pack(anchor="w",pady=5)
    def run():
        try:
            path=install(payload(),dest.get())
            messagebox.showinfo("Installation du code terminée","Ouvrez preparer_studio.cmd pour installer les dépendances, puis lancer_studio.cmd. Aucun modèle IA n'a été installé.")
            os.startfile(path)
        except Exception as exc:messagebox.showerror("Installation non terminée",str(exc))
    ttk.Button(frame,text="Installer le socle",command=run).pack(fill="x",pady=10)
    app.mainloop()

if __name__=="__main__":main()
