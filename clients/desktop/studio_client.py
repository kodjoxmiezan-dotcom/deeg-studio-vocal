"""Windows/macOS/Linux launcher for the private HTTPS studio.
Only the server address is persisted. The system browser handles TLS.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
import webbrowser

def normalize(value):
    u=urlsplit(value.strip())
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("","/"):
        raise ValueError("Saisissez l'adresse HTTPS du studio, sans identifiants ni chemin.")
    if any(ord(ch)<33 or ch=="\\" for ch in u.netloc):
        raise ValueError("Adresse invalide.")
    port=u.port
    if port is not None and not 1<=port<=65535:raise ValueError("Port invalide.")
    return "https://"+u.netloc+"/"

def config():
    base=Path(os.getenv("APPDATA") or (Path.home()/".config"))
    return base/"EbouleStudio"/"client.json"

def main():
    import tkinter as tk
    from tkinter import ttk
    app=tk.Tk();app.title("Éboulé Studio — Client");app.geometry("580x290");app.minsize(360,260)
    box=ttk.Frame(app,padding=20);box.pack(fill="both",expand=True)
    ttk.Label(box,text="ÉBOULÉ STUDIO",font=("Arial",22,"bold")).pack(anchor="w")
    ttk.Label(box,text="Client privé : les agents travaillent sur le studio principal.",wraplength=480).pack(anchor="w",pady=10)
    address=tk.StringVar()
    try:address.set(normalize(json.loads(config().read_text(encoding="utf8"))["url"]))
    except (OSError,ValueError,KeyError,TypeError):pass
    ttk.Entry(box,textvariable=address).pack(fill="x",pady=8)
    status=tk.StringVar(value="Adresse HTTPS requise ; aucun jeton conservé.")
    def connect():
        try:
            url=normalize(address.get());path=config();path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps({"url":url}),encoding="utf8")
            if not webbrowser.open(url):raise ValueError("Navigateur indisponible.")
            status.set("Vérifiez le certificat dans le navigateur.")
        except (OSError,ValueError) as exc:status.set(str(exc))
    def forget():
        config().unlink(missing_ok=True);address.set("");status.set("Adresse effacée.")
    ttk.Button(box,text="Ouvrir le studio",command=connect).pack(fill="x",pady=4)
    ttk.Button(box,text="Effacer l’adresse",command=forget).pack(fill="x",pady=4)
    ttk.Label(box,textvariable=status,wraplength=480).pack(anchor="w",pady=8)
    app.mainloop()

if __name__=="__main__":main()
