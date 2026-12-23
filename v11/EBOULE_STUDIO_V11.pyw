"""Interface graphique sans terminal pour les missions Muse et les ateliers historiques."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os, sys, threading, subprocess, webbrowser
from pathlib import Path
from muse_studio import *

class Studio(tk.Tk):
    def __init__(self):
        super().__init__(); self.title("ÉBOULÉ STUDIO V11 — Mes missions"); self.geometry("1050x795"); self.minsize(760,620)
        self.p=None; self.sources=[]; self.busy=False
        style=ttk.Style(self); style.theme_use("clam"); style.configure("TButton",padding=8); style.configure("TLabel",font=("Arial",11)); style.configure("Title.TLabel",font=("Arial",22,"bold"),foreground="#155e75")
        main=ttk.Frame(self,padding=20); main.pack(fill="both",expand=True)
        ttk.Label(main,text="ÉBOULÉ STUDIO",style="Title.TLabel").pack(anchor="w")
        ttk.Label(main,text="Une mission, trois ateliers. Préparer, valider, produire.").pack(anchor="w",pady=(3,14))
        services=ttk.LabelFrame(main,text="Services",padding=8); services.pack(fill="x")
        for label,url in [("Ouvrir Muse.ai",MUSE),("Connecter Muse Code",CODE),("Aide Meta", "https://dev.meta.ai/docs/muse-code")]:
            ttk.Button(services,text=label,command=lambda u=url:webbrowser.open(u)).pack(side="left",padx=3)
        ttk.Button(services,text="Installer Muse Code",command=self.install_engine).pack(side="left",padx=3)
        ttk.Button(services,text="Vérifier Muse Code",command=self.check).pack(side="left",padx=3)
        ttk.Button(services,text="Authentifier localement",command=self.auth_local).pack(side="left",padx=3)
        self.status=tk.StringVar(value="Muse Code : présence locale à vérifier. Muse.ai : session dans le navigateur.")
        ttk.Label(main,textvariable=self.status,wraplength=930).pack(anchor="w",pady=8)
        self.atelier=tk.StringVar(value=ATELIERS[0]); row=ttk.Frame(main); row.pack(fill="x")
        for a in ATELIERS: ttk.Radiobutton(row,text=a,variable=self.atelier,value=a).pack(side="left",padx=9)
        ttk.Label(main,text="Ma mission").pack(anchor="w",pady=(10,3))
        self.text=tk.Text(main,height=5,wrap="word",font=("Arial",12)); self.text.pack(fill="x")
        row=ttk.Frame(main); row.pack(fill="x",pady=6)
        ttk.Button(row,text="Joindre des documents",command=self.attach).pack(side="left")
        self.count=tk.StringVar(value="Aucun document"); ttk.Label(row,textvariable=self.count).pack(side="left",padx=8)
        ttk.Button(row,text="Créer la mission",command=self.create_mission).pack(side="left",padx=5)
        ttk.Button(row,text="Reprendre une mission",command=self.resume).pack(side="left")
        self.where=tk.StringVar(value="Aucune mission sélectionnée"); ttk.Label(main,textvariable=self.where,wraplength=930).pack(anchor="w",pady=6)
        self.agree=tk.BooleanVar(value=False); ttk.Checkbutton(main,text="J'autorise l'envoi des pièces à Muse Code et l'utilisation de son quota / de sa facturation configurée.",variable=self.agree).pack(anchor="w")
        actions=ttk.Frame(main); actions.pack(fill="x",pady=8)
        for label,fn in [("Préparer avec Muse Code",lambda:self.run("preparer")),("Copier pour Muse.ai",self.handoff),("Lire / importer les documents",lambda:self.open_dir("validation")),("Corriger",self.edit),("Valider les documents",self.approve)]:
            ttk.Button(actions,text=label,command=fn).pack(side="left",padx=2)
        actions=ttk.Frame(main); actions.pack(fill="x",pady=3)
        for label,fn in [("Produire",lambda:self.run("produire")),("Voir / importer les résultats",lambda:self.open_dir("resultats")),("Valider le résultat final",self.accept),("Ouvrir les ateliers locaux avancés",self.legacy)]:
            ttk.Button(actions,text=label,command=fn).pack(side="left",padx=2)
        self.log=tk.Text(main,height=7,wrap="word",font=("Arial",10)); self.log.pack(fill="both",expand=True,pady=10); self.log.insert("end","Les outils historiques sont conservés. Les missions Muse.ai utilisent le navigateur ; Muse Code exécute les tâches depuis ce studio lorsque le moteur est installé et authentifié.\n")
    def say(self,t): self.log.insert("end",str(t)+"\n"); self.log.see("end")
    def check(self):
        path=locate_muse(); self.status.set("Muse Code détecté : "+path if path else "Muse Code non détecté sur cet ordinateur. L'installation et l'authentification locales restent nécessaires.")
    def auth_local(self):
        try:
            exe=locate_muse()
            if not exe:raise ValueError("Installez d’abord Muse Code.")
            p=ROOT.parent/"Connexion Muse"; p.mkdir(parents=True,exist_ok=True)
            if os.name=="nt":subprocess.Popen([exe],cwd=p,creationflags=getattr(subprocess,"CREATE_NEW_CONSOLE",0))
            else:
                terminal=shutil.which("x-terminal-emulator")
                if not terminal:raise RuntimeError("Ouvrez l’aide officielle Meta pour l’authentification sur ce système.")
                subprocess.Popen([terminal,"-e",exe],cwd=p)
            self.say("Suivez les choix de connexion Meta dans la fenêtre ouverte. Fermez-la ensuite. Aucun mot de passe dans Éboulé Studio.")
        except Exception as e:self.showerr(e)
    def install_engine(self):
        if self.busy:return
        if not messagebox.askyesno("Installation","Télécharger et exécuter l’installateur officiel Meta en arrière-plan ?"):return
        self.busy=True; self.say("Installation de Muse Code en cours.")
        def worker():
            try:msg=install_muse()
            except Exception as e:msg="Installation non confirmée : "+str(e)
            self.after(0,lambda:self.finish(msg))
        threading.Thread(target=worker,daemon=True).start()
    def attach(self):
        self.sources=list(filedialog.askopenfilenames()); self.count.set(f"{len(self.sources)} document(s)")
    def need(self):
        if self.p is None: raise ValueError("Créez ou reprenez une mission.")
        if self.busy: raise ValueError("Une mission est déjà en cours.")
        return self.p
    def showerr(self,exc): messagebox.showerror("Éboulé Studio",str(exc))
    def create_mission(self):
        try:
            if self.busy: raise ValueError("Une mission est en cours.")
            self.p=create(self.atelier.get(),self.text.get("1.0","end"),self.sources); self.where.set(str(self.p)); self.say("Mission créée.")
        except Exception as e:self.showerr(e)
    def resume(self):
        try:
            if self.busy: raise ValueError("Une mission est en cours.")
            n=filedialog.askdirectory(initialdir=str(ROOT)); p=Path(n)
            if not n:return
            s=load(p); self.p=p; self.atelier.set(s["atelier"]); self.text.delete("1.0","end"); self.text.insert("1.0",s["mission"]); self.where.set(str(p)); self.say("Mission reprise : "+s["phase"])
        except Exception as e:self.showerr(e)
    def open_dir(self,name):
        try:
            p=self.need()/name
            if os.name=="nt":os.startfile(p)
            elif sys.platform=="darwin":subprocess.Popen(["open",str(p)])
            else:subprocess.Popen(["xdg-open",str(p)])
        except Exception as e:self.showerr(e)
    def handoff(self):
        try:
            p=self.need(); phase="produire" if is_validated(p) else "preparer"; self.clipboard_clear(); self.clipboard_append(prompt(p,phase)); self.update(); webbrowser.open(MUSE); self.say("Instruction copiée. Collez-la dans Muse.ai et joignez uniquement les sources autorisées. Rapatriez les documents / résultats dans le dossier correspondant. Aucun envoi automatique.")
        except Exception as e:self.showerr(e)
    def edit(self):
        try:
            p=self.need(); d=tk.Toplevel(self); d.title("Corrections"); box=tk.Text(d,height=9,width=65); box.pack()
            def save():
                try:correct(p,box.get("1.0","end")); d.destroy(); self.say("Corrections enregistrées. Préparez une nouvelle version, puis validez.")
                except Exception as e:self.showerr(e)
            ttk.Button(d,text="Enregistrer",command=save).pack(pady=6)
        except Exception as e:self.showerr(e)
    def approve(self):
        try:
            p=self.need()
            if messagebox.askyesno("Validation","Confirmez-vous avoir lu et approuvé tous les documents ?"):approve(p); self.say("Documents approuvés.")
        except Exception as e:self.showerr(e)
    def accept(self):
        try:
            p=self.need()
            if messagebox.askyesno("Validation finale","Confirmez-vous avoir contrôlé les livrables ?"):accept(p); self.say("Production validée.")
        except Exception as e:self.showerr(e)
    def run(self,phase):
        try:
            p=self.need(); auth=self.agree.get()
            if not auth:raise ValueError("Cochez l'autorisation d'envoi et de consommation du quota.")
            if phase=="produire" and not is_validated(p):raise ValueError("Validez d'abord les documents.")
            if not locate_muse():raise ValueError("Muse Code n'est pas installé sur cet ordinateur.")
            self.busy=True; self.say("Muse Code travaille. Les résultats seront enregistrés dans le dossier de mission.")
            def worker():
                try:message=run_code(p,phase,auth)
                except Exception as e:message="Échec : "+str(e)
                self.after(0,lambda:self.finish(message))
            threading.Thread(target=worker,daemon=True).start()
        except Exception as e:self.showerr(e)
    def finish(self,message):self.busy=False; self.agree.set(False); self.say(message)
    def legacy(self):
        try:
            start=Path(__file__).resolve().parent
            candidates=[start/"STUDIO_LOCAL"/"scripts"/"interface_studio.py", start/"scripts"/"interface_studio.py"]
            n=filedialog.askdirectory(title="Sélectionnez votre studio V10 existant (Annuler : ouvrir le pilote inclus)")
            target=Path(n)/"scripts"/"interface_studio.py" if n else next((x for x in candidates if x.is_file()),None)
            if target is None:return
            if not target.is_file():raise ValueError("Studio local introuvable.")
            root=target.parent.parent
            interpreters=[root/".venv"/"Scripts"/"pythonw.exe",root/".venv"/"bin"/"python",root/"venv"/"Scripts"/"pythonw.exe",root/"venv"/"bin"/"python",Path(sys.executable)]
            exe=next(x for x in interpreters if x.is_file())
            subprocess.Popen([str(exe),str(target)],cwd=str(root)); self.say("Ateliers avancés lancés.")
        except Exception as e:self.showerr(e)

if __name__=="__main__":Studio().mainloop()
