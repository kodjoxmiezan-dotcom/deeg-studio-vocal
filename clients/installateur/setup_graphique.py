"""Installation Windows graphique : socle auto-provisionné, aucune commande utilisateur.
Le statut intégral reste interdit tant que les moteurs neuronaux ne sont pas qualifiés.
"""
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from zipfile import ZipFile
from setup_studio import install, payload
from protection_studio import write_password, verify

DOWNLOADS={
 "uv":("https://github.com/astral-sh/uv/releases/download/0.9.30/uv-x86_64-pc-windows-msvc.zip",
       "875981be7908295937dee09532bb66d576986d4f223259e171b0c767c885897a",21763186),
 "ffmpeg":("https://github.com/GyanD/codexffmpeg/releases/download/8.0.1/ffmpeg-8.0.1-essentials_build.zip",
           "e2aaeaa0fdbc397d4794828086424d4aaa2102cef1fb6874f6ffd29c0b88b673",106259850)
}
REMAINING=["Modèles de scénario et de vision Ollama","ComfyUI et poids image/vidéo",
           "ACE Music et poids musicaux","Chatterbox et poids vocaux",
           "Seed-VC/Demucs et poids chant","Faster-Whisper et modèle",
           "Wan-Dancer et InfiniteTalk avec profils qualifiés","Vérification réelle de la chaîne neuronale"]
MARKER=".installation-eboule.json"

def digest(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def download(key,folder,progress):
    url,sha,size=DOWNLOADS[key];folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(key+".zip")
    if dest.is_file() and dest.stat().st_size==size and digest(dest)==sha:return dest
    tmp=dest.with_suffix(".part")
    try:
        with urllib.request.urlopen(url,timeout=60) as response,tmp.open("wb") as out:
            if not response.geturl().startswith("https://"):raise ValueError("Transport non sécurisé.")
            count=0
            while True:
                block=response.read(1024*1024)
                if not block:break
                count+=len(block)
                if count>size:raise ValueError("Taille excessive.")
                out.write(block);progress(f"{key} : {count/1048576:.1f} / {size/1048576:.1f} Mio")
        if count!=size or digest(tmp)!=sha:raise ValueError("Empreinte de téléchargement incorrecte : "+key)
        os.replace(tmp,dest);return dest
    finally:tmp.unlink(missing_ok=True)

def extract_exe(archive,name,target):
    # Extract only the requested executable, never trust archive paths.
    with ZipFile(archive) as z:
        matches=[x for x in z.infolist() if x.filename.rsplit("/",1)[-1]==name]
        if len(matches)!=1 or matches[0].file_size>250*1024**2:raise ValueError("Exécutable absent ou excessif : "+name)
        target.parent.mkdir(parents=True,exist_ok=True)
        tmp=target.with_suffix(".part")
        try:
            with z.open(matches[0]) as src,tmp.open("wb") as out:shutil.copyfileobj(src,out)
            os.replace(tmp,target)
        finally:tmp.unlink(missing_ok=True)

def environment(root):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(("UV_","PIP_","PYTHON"))}
    env.update(UV_PYTHON_INSTALL_DIR=str(root/"runtime"/"python"),
               UV_CACHE_DIR=str(root/"cache"/"uv"),UV_NO_MODIFY_PATH="1",UV_PYTHON_INSTALL_BIN="0",
               UV_NO_PROGRESS="1",UV_NO_CONFIG="1",GRADIO_ANALYTICS_ENABLED="False",
               HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",
               PATH=str(root/"runtime"/"bin")+os.pathsep+env.get("PATH",""))
    return env

def run(args,root,progress,timeout=3600):
    progress("Vérification ou installation : "+Path(str(args[0])).name)
    log=root/"installation.log"
    with log.open("ab") as f:
        result=subprocess.run([str(a) for a in args],cwd=root,env=environment(root),
             stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=timeout,
             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if result.returncode:raise RuntimeError("Étape non terminée. Consultez le journal graphique : "+Path(str(args[0])).name)

def state(root,status):
    temp=root/(MARKER+".tmp")
    temp.write_text(json.dumps({"schema":1,"edition":"pilote-07D","status":status,"payload_sha256":digest(payload()),"remaining":REMAINING},ensure_ascii=False),encoding="utf8")
    os.replace(temp,root/MARKER)

def provision(root,password,progress):
    root=Path(root).resolve()
    if sys.platform!="win32" or platform.machine().lower() not in ("amd64","x86_64"):
        raise ValueError("Cette édition pilote cible Windows x64.")
    if not 10<=len(password)<=128:raise ValueError("Mot de passe de 10 à 128 caractères.")
    root.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(root.parent).free<8*1024**3:raise ValueError("Au moins 8 Gio libres sont requis pour le socle pilote.")
    if root.exists():
        try:old=json.loads((root/MARKER).read_text(encoding="utf8"))
        except (OSError,ValueError):raise ValueError("Dossier existant non reconnu ; aucune modification.")
        if old.get("edition")!="pilote-07D" or old.get("payload_sha256")!=digest(payload()) or old.get("status") not in ("socle_en_cours","installation_incomplete","socle_verifie_moteurs_restants"):
            raise ValueError("Installation différente : choisissez un nouveau dossier.")
        if not verify(root/".studio-auth.json",password):raise ValueError("Mot de passe incorrect ; reprise refusée.")
        if old["status"]=="socle_verifie_moteurs_restants":return root
    else:
        install(payload(),root)
        write_password(root/".studio-auth.json",password)
    state(root,"socle_en_cours")
    try:
        bins=root/"runtime"/"bin";cache=root/"cache"
        uv=bins/"uv.exe";extract_exe(download("uv",cache,progress),"uv.exe",uv)
        arc=download("ffmpeg",cache,progress)
        for name in ("ffmpeg.exe","ffprobe.exe"):extract_exe(arc,name,bins/name)
        progress("Installation de Python privé")
        run([uv,"python","install","3.11","--no-bin"],root,progress)
        if not (root/".venv"/"Scripts"/"python.exe").is_file():
            run([uv,"venv","--managed-python","--python","3.11",root/".venv"],root,progress)
        py=root/".venv"/"Scripts"/"python.exe"
        progress("Installation des bibliothèques du studio")
        run([uv,"pip","install","--python",py,"--index-url","https://pypi.org/simple",
             "-r","requirements-interface.txt","-r","requirements-multipiste.txt"],root,progress)
        run([bins/"ffmpeg.exe","-version"],root,progress,60)
        run([bins/"ffprobe.exe","-version"],root,progress,60)
        run([py,"-c","import sys;sys.path.insert(0,'scripts');import gradio,opentimelineio,numpy,PIL,interface_studio;interface_studio.creer_interface()"],root,progress,300)
        state(root,"socle_verifie_moteurs_restants")
        return root
    except BaseException:
        state(root,"installation_incomplete");raise

def launch(root):
    root=Path(root)
    marker=json.loads((root/MARKER).read_text(encoding="utf8"))
    if marker.get("status")!="socle_verifie_moteurs_restants" or not (root/".studio-auth.json").is_file():
        raise ValueError("Installation pilote non vérifiée.")
    py=root/".venv"/"Scripts"/"pythonw.exe"
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    env=environment(root);env["EBOULE_STUDIO_PORT"]=str(port)
    with (root/"studio.log").open("ab") as log:
        process=subprocess.Popen([str(py),str(root/"scripts"/"interface_studio.py")],cwd=root,env=env,
              stdout=log,stderr=log,stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    return process,port

def shortcut(exe):
    import win32com.client
    folder=Path(os.environ["APPDATA"])/"Microsoft"/"Windows"/"Start Menu"/"Programs"/"Eboule Studio"
    folder.mkdir(parents=True,exist_ok=True)
    link=win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(folder/"Eboule Studio - pilote.lnk"))
    link.TargetPath=str(exe);link.WorkingDirectory=str(exe.parent);link.Save()

def main():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    import threading,queue,webbrowser
    app=tk.Tk();app.title("Éboulé Studio — Installation graphique pilote");app.geometry("820x650");app.minsize(700,560)
    style=ttk.Style();style.configure("Title.TLabel",font=("Segoe UI",23,"bold"),foreground="#123b3b")
    panel=ttk.Frame(app,padding=24);panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="ÉBOULÉ STUDIO",style="Title.TLabel").pack(anchor="w")
    ttk.Label(panel,text="AFRICA CREATIVE INTELLIGENCE · Édition personnelle",font=("Segoe UI",11)).pack(anchor="w")
    pages=["Création audiovisuelle : scénario, images, musique et montage.",
           "Voix et cinéma : références personnelles, voix africaines, dialogues.",
           "Danse : personnages ivoiriens, uniformes et tenues chorégraphiques.",
           "Agents : missions, suivi, qualification et correction ciblée.",
           "Mobilité : pilotage privé depuis les appareils connectés."]
    ttk.Label(panel,text="\n".join("• "+p for p in pages),wraplength=740,justify="left").pack(anchor="w",pady=12)
    ttk.Label(panel,text="Pilote technique : le socle se télécharge automatiquement. Les modèles neuronaux restent à intégrer ; cette édition ne constitue pas l'installation intégrale.",wraplength=740).pack(anchor="w",pady=5)
    dest=tk.StringVar(value=str(Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"EbouleStudio"/"pilote-07D"))
    ttk.Label(panel,text="Dossier de destination (nouveau dossier)").pack(anchor="w")
    row=ttk.Frame(panel);row.pack(fill="x");ttk.Entry(row,textvariable=dest).pack(side="left",fill="x",expand=True)
    def choose():
        p=filedialog.askdirectory(title="Choisir le dossier parent")
        if p:dest.set(str(Path(p)/"EbouleStudio-pilote-07D"))
    ttk.Button(row,text="Parcourir",command=choose).pack(side="right")
    password=tk.StringVar();confirm=tk.StringVar()
    for label,var in (("Mot de passe personnel (10 caractères minimum)",password),("Confirmer le mot de passe",confirm)):
        ttk.Label(panel,text=label).pack(anchor="w",pady=(8,0));ttk.Entry(panel,textvariable=var,show="*").pack(fill="x")
    status=tk.StringVar(value="Prêt pour la préparation automatique du socle pilote.")
    ttk.Label(panel,textvariable=status,wraplength=740).pack(anchor="w",pady=10)
    bar=ttk.Progressbar(panel,mode="indeterminate");bar.pack(fill="x")
    events=queue.Queue();busy=False
    def start():
        nonlocal busy
        if busy:return
        if password.get()!=confirm.get() or len(password.get())<10:
            messagebox.showerror("Mot de passe","Les deux mots de passe doivent correspondre.");return
        if not messagebox.askyesno("Téléchargements","Autoriser les téléchargements des composants du socle depuis GitHub, Astral et PyPI ?"):return
        root=Path(dest.get());secret=password.get();password.set("");confirm.set("")
        busy=True;btn.config(state="disabled");bar.start()
        def work():
            try:
                p=provision(root,secret,lambda msg:events.put(("progress",msg)))
                exe=p/"EBOULE_STUDIO.exe"
                if getattr(sys,"frozen",False):
                    shutil.copy2(sys.executable,exe)
                    import pythoncom
                    pythoncom.CoInitialize()
                    try:shortcut(exe)
                    finally:pythoncom.CoUninitialize()
                events.put(("done",str(p)))
            except Exception as exc:events.put(("error",str(exc)))
        threading.Thread(target=work,daemon=False).start()
    def tick():
        nonlocal busy
        try:
            while True:
                kind,msg=events.get_nowait()
                status.set(msg)
                if kind!="progress":
                    busy=False;bar.stop();btn.config(state="normal")
                    if kind=="done":messagebox.showinfo("Socle vérifié, installation intégrale NON achevée",
                       "Le socle est installé. Les moteurs neuronaux restent à intégrer. Aucun statut d'installation intégrale n'est attribué.")
                    else:messagebox.showerror("Installation interrompue",msg)
        except queue.Empty:pass
        app.after(150,tick)
    btn=ttk.Button(panel,text="Installer ou reprendre le socle pilote",command=start);btn.pack(fill="x",pady=12)
    def open_log():
        log=Path(dest.get())/"installation.log"
        if log.is_file():os.startfile(log)
        else:messagebox.showinfo("Journal","Aucun journal disponible.")
    ttk.Button(panel,text="Consulter le journal",command=open_log).pack(anchor="w")
    app.protocol("WM_DELETE_WINDOW",lambda:messagebox.showinfo("Installation","Une étape est en cours.") if busy else app.destroy())
    app.after(150,tick);app.mainloop()

def desktop():
    import tkinter as tk
    from tkinter import ttk,messagebox
    import webbrowser
    root=Path(sys.executable).resolve().parent
    app=tk.Tk();app.title("Éboulé Studio — Lanceur personnel");app.geometry("580x240")
    status=tk.StringVar(value="Socle pilote ; moteurs neuronaux non homologués.")
    ttk.Label(app,text="ÉBOULÉ STUDIO",font=("Segoe UI",23,"bold")).pack(pady=15)
    ttk.Label(app,textvariable=status,wraplength=540).pack(pady=10)
    process=None
    def open_studio():
        nonlocal process
        if process and process.poll() is None:return
        try:process,port=launch(root)
        except Exception as exc:messagebox.showerror("Démarrage",str(exc));return
        status.set("Démarrage du studio privé…")
        deadline=time.monotonic()+120
        def check():
            if process.poll() is not None or time.monotonic()>deadline:
                status.set("Démarrage non confirmé. Consultez studio.log.");return
            try:
                with socket.create_connection(("127.0.0.1",port),timeout=.2):pass
            except OSError:app.after(500,check);return
            webbrowser.open(f"http://127.0.0.1:{port}/")
            status.set("Connectez-vous avec l'identifiant studio et votre mot de passe.")
        check()
    def close():
        if process and process.poll() is None:
            if not messagebox.askyesno("Fermer","Arrêter le studio et ses missions actives ?"):return
            process.terminate()
        app.destroy()
    ttk.Button(app,text="Ouvrir le studio",command=open_studio).pack(pady=8)
    app.protocol("WM_DELETE_WINDOW",close);app.mainloop()

if __name__=="__main__":
    if sys.platform=="win32":
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    if getattr(sys,"frozen",False) and Path(sys.executable).name.lower()=="eboule_studio.exe":desktop()
    else:main()
