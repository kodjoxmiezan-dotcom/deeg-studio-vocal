"""Éboulé Studio V11.4 — Interface de mission Muse.ai."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import os,sys,subprocess,webbrowser,threading,queue
from pathlib import Path
from muse_studio import *
from paperclip_bridge import Paperclip,snapshot

def open_folder(p):
    if os.name=="nt":os.startfile(p)
    elif sys.platform=="darwin":subprocess.Popen(["open",str(p)])
    else:subprocess.Popen(["xdg-open",str(p)])

class Studio(tk.Tk):
    def __init__(self):
        super().__init__(); self.title("ÉBOULÉ STUDIO V11.4 — Muse.ai"); self.geometry("960x740"); self.minsize(760,650); self.p=None; self.sources=[]; self.shared=None; self.last_status=""; self.paperclip=None; self.pc_busy=False; self.pc_results=queue.Queue(); self.pc_last=None; self.pc_failed=None
        settings=ROOT.parent/"studio-settings.json"
        try:
            x=json.loads(settings.read_text(encoding="utf-8")).get("shared"); self.shared=Path(x) if x and Path(x).is_dir() else None
        except (OSError,ValueError):pass
        style=ttk.Style(self); style.theme_use("clam");style.configure("TButton",padding=7);style.configure("Title.TLabel",font=("Arial",24,"bold"),foreground="#155e75");style.configure("TLabel",font=("Arial",11))
        main=ttk.Frame(self,padding=18);main.pack(fill="both",expand=True)
        ttk.Label(main,text="ÉBOULÉ STUDIO",style="Title.TLabel").pack(anchor="w")
        bar=ttk.Frame(main);bar.pack(fill="x",pady=(5,12))
        ttk.Label(bar,text="Muse.ai · Agent unique de production").pack(side="left")
        ttk.Button(bar,text="Ouvrir Muse.ai",command=lambda:webbrowser.open(MUSE)).pack(side="right")
        ttk.Button(bar,text="Paperclip",command=self.configure_paperclip).pack(side="right",padx=5)
        ttk.Button(bar,text="Dossier partagé",command=self.configure_shared).pack(side="right",padx=5)
        self.atelier=tk.StringVar(value=ATELIERS[0]); row=ttk.Frame(main);row.pack(fill="x")
        for i,a in enumerate(ATELIERS):
            ttk.Radiobutton(row,text=a,value=a,variable=self.atelier).grid(row=i//2,column=i%2,sticky="w",padx=8,pady=3)
        row.columnconfigure(0,weight=1);row.columnconfigure(1,weight=1)
        ttk.Label(main,text="Ma mission").pack(anchor="w",pady=(12,4))
        self.text=tk.Text(main,height=5,wrap="word",font=("Arial",12));self.text.pack(fill="x")
        row=ttk.Frame(main);row.pack(fill="x",pady=7)
        ttk.Button(row,text="Joindre les sources",command=self.attach).pack(side="left")
        self.count=tk.StringVar(value="Aucun document");ttk.Label(row,textvariable=self.count).pack(side="left",padx=7)
        ttk.Button(row,text="Créer / enregistrer",command=self.create_mission).pack(side="left",padx=4)
        ttk.Button(row,text="Reprendre",command=self.resume).pack(side="left")
        self.status=tk.StringVar(value="Aucune mission");ttk.Label(main,textvariable=self.status,wraplength=900).pack(anchor="w",pady=4)
        phase1=ttk.LabelFrame(main,text="1 — Préparation et validation",padding=8);phase1.pack(fill="x",pady=6)
        for label,fn in [("Préparer avec Muse.ai",lambda:self.send("preparer")),("Recevoir les documents",lambda:self.receive("preparer")),("Lire",lambda:self.view("validation")),("Corriger",lambda:self.feedback("preparer")),("Valider",self.validate_plan)]:
            ttk.Button(phase1,text=label,command=fn).pack(side="left",padx=2)
        phase2=ttk.LabelFrame(main,text="2 — Production et validation finale",padding=8);phase2.pack(fill="x",pady=6)
        for label,fn in [("Produire avec Muse.ai",lambda:self.send("produire")),("Recevoir la production",lambda:self.receive("produire")),("Examiner les livrables",lambda:self.view("resultats")),("Corriger",lambda:self.feedback("produire")),("Valider",self.validate_final)]:
            ttk.Button(phase2,text=label,command=fn).pack(side="left",padx=2)
        ttk.Button(main,text="Mes créations",command=self.library).pack(anchor="w",pady=6)
        self.log=tk.Text(main,height=6,wrap="word",font=("Arial",10));self.log.pack(fill="both",expand=True);self.say("Échanges avec Muse.ai : un seul ZIP de mission à joindre, un ZIP de résultats à importer. Vous pouvez aussi configurer un dossier partagé synchronisé pour recevoir automatiquement les résultats. Le connecteur Muse et la tâche de lecture restent à activer.")
        self.after(5000,self.poll)
    def configure_paperclip(self):
        d=tk.Toplevel(self);d.title("Pilotage Paperclip (facultatif)")
        ttk.Label(d,text="Seuls l'identifiant de mission, l'atelier et les états sont transmis.\nMuse.ai reste le seul moteur. Clé conservée en mémoire uniquement.").pack(padx=12,pady=8)
        vals=[]
        for label,default,secret in [("Adresse du serveur","http://localhost:3100",False),("Identifiant entreprise","",False),("Clé API Paperclip","",True)]:
            ttk.Label(d,text=label).pack(anchor="w",padx=12);e=ttk.Entry(d,width=55,show="*" if secret else "");e.insert(0,default);e.pack(padx=12,pady=3);vals.append(e)
        def connect():
            try:
                self.paperclip=Paperclip(*(e.get() for e in vals));self.pc_last=None;self.pc_failed=None;d.destroy()
                self.say("Pilotage Paperclip configuré pour cette session. Test sur la prochaine mission.")
                self.sync_paperclip()
            except Exception as e:self.error(e)
        ttk.Button(d,text="Connecter et synchroniser",command=connect).pack(pady=8)
        def disconnect():
            self.paperclip=None;self.pc_last=None;self.pc_failed=None;d.destroy();self.say("Paperclip déconnecté localement.")
        ttk.Button(d,text="Désactiver le pilotage",command=disconnect).pack(pady=4)
    def sync_paperclip(self):
        while not self.pc_results.empty():
            key,result=self.pc_results.get_nowait();self.pc_busy=False
            if isinstance(result,Exception):
                self.pc_failed=key;self.say("Pilotage Paperclip : "+str(result)+" ; ouvrez Paperclip pour réessayer.")
            else:
                self.pc_last=key;self.say("Pilotage Paperclip synchronisé.")
        if not self.paperclip or not self.p or self.pc_busy:return
        p=self.p;client=self.paperclip;data=snapshot(p);key=(id(client),str(p),data)
        if key in (self.pc_last,self.pc_failed):return
        self.pc_busy=True
        def worker():
            try:self.pc_results.put((key,client.sync(p,data)))
            except Exception as e:self.pc_results.put((key,e))
        threading.Thread(target=worker,daemon=True).start()
    def configure_shared(self):
        try:
            n=filedialog.askdirectory(title="Choisir le dossier PRIVÉ synchronisé avec Muse.ai (Drive ou Dropbox)")
            if not n:return
            self.shared=Path(n);ROOT.parent.mkdir(parents=True,exist_ok=True);write_json(ROOT.parent/"studio-settings.json",{"shared":str(self.shared.resolve())}); (self.shared/"INSTRUCTIONS_MUSE.txt").write_text(connection_instructions(),encoding="utf-8"); self.clipboard_clear(); self.clipboard_append(connection_instructions());self.say("Dossier partagé configuré localement. Instructions copiées ; autorisez le connecteur et configurez la tâche de lecture dans Muse.ai. Aucun service activé automatiquement.")
        except Exception as e:self.error(e)
    def poll(self):
        try:
            if self.p and self.shared and load(self.p).get("pending"):
                msg,changed=pending_status(self.p,self.shared)
                if msg!=self.last_status:self.say(msg);self.last_status=msg
                if changed:self.refresh()
        except Exception as e:self.say("Retour à vérifier : "+str(e))
        finally:
            try:self.sync_paperclip()
            except Exception as e:self.say("Pilotage Paperclip : "+str(e))
            self.after(5000,self.poll)
    def say(self,t):self.log.insert("end",str(t)+"\n");self.log.see("end")
    def error(self,e):messagebox.showerror("Éboulé Studio",str(e))
    def need(self):
        if not self.p:raise ValueError("Créez ou reprenez une mission.")
        return self.p
    def refresh(self):self.status.set(f"{load(self.need())['phase']} · {self.need().name}")
    def attach(self):
        self.sources=list(filedialog.askopenfilenames());self.count.set(f"{len(self.sources)} document(s)")
    def create_mission(self):
        try:
            if self.p and not messagebox.askyesno("Nouvelle mission","Conserver la mission actuelle et en créer une nouvelle ?"):return
            self.p=create(self.atelier.get(),self.text.get("1.0","end"),self.sources);self.refresh();self.say("Mission créée.")
        except Exception as e:self.error(e)
    def resume(self):
        try:
            n=filedialog.askdirectory(initialdir=str(ROOT))
            if not n:return
            p=Path(n);s=load(p);self.p=p;
            if s.get("pending"):self.shared=Path(s["pending"]["folder"])
            self.atelier.set(s["atelier"]);self.text.delete("1.0","end");self.text.insert("1.0",s["mission"]);self.refresh();self.say("Mission reprise.")
        except Exception as e:self.error(e)
    def send(self,phase):
        try:
            if not self.p:self.create_mission()
            p=self.need()
            if phase=="produire" and not validated(p):raise ValueError("Validez d'abord les documents.")
            if not messagebox.askyesno("Transmission","Préparer l'archive pour Muse.ai ? Seules les ressources autorisées doivent être jointes au chat."):return
            if self.shared:
                job=enqueue(p,phase,self.shared); self.say("Mission déposée : "+job.name+". Attente de la prise en charge par Muse.ai.");return
            path,instruction=export(p,phase);self.clipboard_clear();self.clipboard_append(instruction);self.update();webbrowser.open(MUSE);open_folder(path.parent)
            self.say("Archive prête : "+path.name+". Joignez ce seul ZIP au chat Muse.ai et collez l'instruction. Aucun transfert automatique ni lancement de génération effectué par ce bouton.")
        except Exception as e:self.error(e)
    def receive(self,phase):
        try:
            p=self.need();names=filedialog.askopenfilenames(title="Sélectionnez le ZIP ou les fichiers retournés par Muse.ai")
            if not names:return
            n=import_files(p,names,phase);self.refresh();self.say(f"{n} fichier(s) importé(s). Vérifiez le contenu.")
        except Exception as e:self.error(e)
    def view(self,folder):
        try:open_folder(self.need()/folder)
        except Exception as e:self.error(e)
    def feedback(self,phase):
        try:
            p=self.need();d=tk.Toplevel(self);d.title("Demander une correction");b=tk.Text(d,height=8,width=70);b.pack(padx=8,pady=8)
            def save():
                try:correct(p,b.get("1.0","end"),phase);d.destroy();self.refresh();self.say("Correction enregistrée. Renvoi vers Muse.ai disponible.")
                except Exception as e:self.error(e)
            ttk.Button(d,text="Enregistrer",command=save).pack(pady=8)
        except Exception as e:self.error(e)
    def validate_plan(self):
        try:
            if messagebox.askyesno("Validation","Avez-vous lu et approuvé les documents ?"):approve(self.need());self.refresh();self.say("Préparation approuvée.")
        except Exception as e:self.error(e)
    def validate_final(self):
        try:
            if messagebox.askyesno("Validation","Avez-vous vérifié les livrables ?"):accept(self.need());self.refresh();self.say("Production validée.")
        except Exception as e:self.error(e)
    def library(self):
        try:ROOT.mkdir(parents=True,exist_ok=True);open_folder(ROOT)
        except Exception as e:self.error(e)
if __name__=="__main__":Studio().mainloop()
