"""Éboulé Studio V11.5 — Interface de mission Muse.ai."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import os,sys,subprocess,webbrowser,threading,queue
from pathlib import Path
from muse_studio import *
from paperclip_bridge import Paperclip,snapshot
from voice_studio import VoiceStudio,RELEASES

def open_folder(p):
    if os.name=="nt":os.startfile(p)
    elif sys.platform=="darwin":subprocess.Popen(["open",str(p)])
    else:subprocess.Popen(["xdg-open",str(p)])

class Studio(tk.Tk):
    def __init__(self):
        super().__init__(); self.title("ÉBOULÉ STUDIO V11.5 — Muse.ai"); self.geometry("960x740"); self.minsize(760,650); self.p=None; self.sources=[]; self.shared=None; self.last_status=""; self.paperclip=None; self.pc_busy=False; self.pc_results=queue.Queue(); self.pc_last=None; self.pc_failed=None
        settings=ROOT.parent/"studio-settings.json"
        try:
            x=json.loads(settings.read_text(encoding="utf-8")).get("shared"); self.shared=Path(x) if x and Path(x).is_dir() else None
        except (OSError,ValueError):pass
        style=ttk.Style(self); style.theme_use("clam");style.configure("TButton",padding=7);style.configure("Title.TLabel",font=("Arial",24,"bold"),foreground="#155e75");style.configure("TLabel",font=("Arial",11))
        main=ttk.Frame(self,padding=18);main.pack(fill="both",expand=True)
        ttk.Label(main,text="ÉBOULÉ STUDIO",style="Title.TLabel").pack(anchor="w")
        bar=ttk.Frame(main);bar.pack(fill="x",pady=(5,12))
        ttk.Label(bar,text="Muse.ai · VoiceStudio local").pack(side="left")
        ttk.Button(bar,text="Ouvrir Muse.ai",command=lambda:webbrowser.open(MUSE)).pack(side="right")
        ttk.Button(bar,text="VoiceStudio",command=self.voice_panel).pack(side="right",padx=5)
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
    def voice_panel(self):
        d=tk.Toplevel(self);d.title("VoiceStudio — Clonage vocal local");d.geometry("720x640")
        d.transient(self)
        wrap=ttk.Frame(d,padding=12);wrap.pack(fill="both",expand=True)
        ttk.Label(wrap,text="Voix autorisées — synthèse locale, sans envoi à Muse.ai.").pack(anchor="w")
        ttk.Button(wrap,text="Télécharger VoiceStudio (GitHub officiel)",command=lambda:webbrowser.open(RELEASES)).pack(anchor="w",pady=5)
        vals=ttk.Frame(wrap);vals.pack(fill="x")
        ttk.Label(vals,text="Port local").grid(row=0,column=0,sticky="w");port=ttk.Entry(vals,width=10);port.insert(0,"3900");port.grid(row=0,column=1)
        ttk.Label(vals,text="Clé locale (si nécessaire)").grid(row=1,column=0,sticky="w");key=ttk.Entry(vals,width=42,show="*");key.grid(row=1,column=1)
        ttk.Label(vals,text="Modèle installé").grid(row=2,column=0,sticky="w");model=ttk.Entry(vals,width=42);model.insert(0,"omnivoice");model.grid(row=2,column=1)
        ttk.Label(wrap,text="Profil autorisé (créé dans VoiceStudio)").pack(anchor="w")
        profiles=ttk.Combobox(wrap,state="readonly");profiles.pack(fill="x")
        status=tk.StringVar(value="Ouvrez VoiceStudio et activez son API locale.")
        data=tk.Text(wrap,height=9,wrap="word");data.pack(fill="both",expand=True,pady=6)
        ttk.Label(wrap,text="Une piste par ligne ; collez un texte ou importez un fichier TXT.").pack(anchor="w")
        def import_text():
            path=filedialog.askopenfilename(filetypes=[("Texte UTF-8","*.txt")],parent=d)
            if path:
                try:data.delete("1.0","end");data.insert("1.0",Path(path).read_text(encoding="utf-8-sig"))
                except Exception as e:messagebox.showerror("VoiceStudio",str(e),parent=d)
        ttk.Button(wrap,text="Importer les textes",command=import_text).pack(anchor="w")
        consent=tk.BooleanVar(value=False)
        ttk.Checkbutton(wrap,text="Je dispose de l'autorisation des personnes et des droits du modèle.",variable=consent).pack(anchor="w",pady=5)
        ttk.Label(wrap,text="OmniVoice : vérifier la licence des poids ; pour un usage commercial, choisir un modèle autorisé.",wraplength=670).pack(anchor="w")
        ttk.Label(wrap,textvariable=status,wraplength=670).pack(anchor="w",pady=5)
        events=queue.Queue();state={"profiles":{},"busy":False}
        def client():return VoiceStudio(port.get(),key.get())
        def start(fn):
            if state["busy"]:return
            state["busy"]=True
            def worker():
                try:events.put(("done",fn()))
                except Exception as e:events.put(("error",str(e)))
            threading.Thread(target=worker,daemon=True).start()
        def refresh_profiles():
            try:
                c=client();status.set("Recherche des profils locaux…");start(lambda:("profiles",c.profiles()))
            except Exception as e:status.set(str(e))
        def generate():
            try:
                if state["busy"]:return
                if not consent.get():raise ValueError("Confirmez les droits avant de produire.")
                v=state["profiles"].get(profiles.get())
                if not v:raise ValueError("Choisissez un profil autorisé.")
                c=client();m=model.get().strip();texts=data.get("1.0","end").splitlines()
                if not messagebox.askyesno("Production locale","Produire les pistes avec ce profil VoiceStudio ?",parent=d):return
                status.set("Synthèse locale en cours…")
                start(lambda:("folder",c.batch(texts,v,m,ROOT.parent/"Voix",True,lambda t:events.put(("progress",t)))))
            except Exception as e:status.set(str(e))
        def poll_voice():
            try:
                while not events.empty():
                    kind,value=events.get_nowait()
                    if kind=="progress":status.set(value);continue
                    state["busy"]=False
                    if kind=="error":status.set(value);continue
                    if value[0]=="profiles":
                        state["profiles"]={f"{name} [{vid}]":vid for vid,name in value[1].items()}
                        profiles["values"]=list(state["profiles"])
                        if state["profiles"]:profiles.current(0)
                        status.set(f"{len(state['profiles'])} profil(s) trouvé(s).")
                    else:
                        status.set("Pistes créées : "+str(value[1]));open_folder(value[1])
            finally:
                if d.winfo_exists():d.after(300,poll_voice)
        ttk.Button(wrap,text="Détecter les profils",command=refresh_profiles).pack(side="left",padx=4)
        ttk.Button(wrap,text="Produire les voix",command=generate).pack(side="left",padx=4)
        def closing():
            if state["busy"]:messagebox.showinfo("VoiceStudio","La tâche locale est en cours. Attendez la fin.",parent=d)
            else:d.destroy()
        d.protocol("WM_DELETE_WINDOW",closing);d.after(300,poll_voice)
    def configure_paperclip(self):
        d=tk.Toplevel(self);d.title("Pilotage Paperclip (facultatif)")
        ttk.Label(d,text="Seuls l'identifiant de mission, l'atelier et les états sont transmis.\nMuse.ai reste le moteur général ; VoiceStudio est local. Clé conservée en mémoire uniquement.").pack(padx=12,pady=8)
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
