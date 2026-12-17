"""Optional Cloudflare text-to-image adapter. Disabled by default.
An operator attestation is NOT a provider billing verification.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import io
from contextlib import contextmanager
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import HTTPError
from PIL import Image
import creation as c
from serveur_hybride import NoRedirect

MODEL="@cf/bytedance/stable-diffusion-xl-lightning"
LIMIT=3 # conservative local request count, not provider Neurons
MAX=12*1024*1024

def day():return dt.datetime.now(dt.timezone.utc).date().isoformat()

def config():
    if os.getenv("EBOULE_CF_FREE_CONFIRMED_UTC")!=day():
        raise ValueError("Confirmez aujourd'hui le plan Workers Free et l'absence de facturation côté fournisseur.")
    account=os.getenv("EBOULE_CF_ACCOUNT","");token=os.getenv("EBOULE_CF_TOKEN","")
    if not re.fullmatch(r"[a-fA-F0-9]{32}",account) or not re.fullmatch(r"[A-Za-z0-9_-]{20,200}",token):
        raise ValueError("Identifiants Cloudflare locaux manquants.")
    return account,token

@contextmanager
def db():
    folder=c.OUT.parent/"quotas-gratuits";folder.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(folder/"cloudflare.sqlite3",timeout=15,isolation_level=None)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS quota(day TEXT PRIMARY KEY, used INTEGER NOT NULL, blocked INTEGER NOT NULL)")
        yield con
    finally:con.close()

def status():
    with db() as con:
        row=con.execute("SELECT used,blocked FROM quota WHERE day=?",(day(),)).fetchone()
    return {"utc":day(),"tentatives":row[0] if row else 0,"limite_locale":LIMIT,
            "bloque":bool(row and row[1]),"plan_confirme_par_operateur":os.getenv("EBOULE_CF_FREE_CONFIRMED_UTC")==day(),
            "note":"Compteur de requêtes local ; ni solde Neurons ni preuve de gratuité du compte."}

def reserve(today):
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        try:
            con.execute("INSERT OR IGNORE INTO quota VALUES(?,0,0)",(today,))
            cur=con.execute("UPDATE quota SET used=used+1 WHERE day=? AND used<? AND blocked=0",(today,LIMIT))
            if cur.rowcount!=1:raise ValueError("Limite locale atteinte ou fournisseur bloqué.")
            con.commit()
        except BaseException:con.rollback();raise

def block(today):
    with db() as con:con.execute("UPDATE quota SET blocked=1 WHERE day=?",(today,))

def image(prompt,consent):
    if consent is not True:raise ValueError("Autorisez l'envoi du texte au fournisseur externe.")
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=500:
        raise ValueError("Description de 1 à 500 caractères.")
    today=day();account,token=config()
    reserve(today)
    url="https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/run/"+MODEL
    req=Request(url,data=json.dumps({"prompt":prompt.strip(),"num_steps":4,"width":768,"height":768}).encode(),
                headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    try:
        with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=60) as res:
            if res.headers.get_content_type() not in ("image/png","image/jpeg"):
                raise ValueError("Réponse non image.")
            data=res.read(MAX+1)
        if not 0<len(data)<=MAX:raise ValueError("Taille invalide.")
        with Image.open(io.BytesIO(data)) as im:
            if max(im.size)>2048 or im.format not in ("PNG","JPEG"):raise ValueError("Image non conforme.")
            im.load();target=c.destination("image-cloudflare","png");im.convert("RGB").save(target)
        return str(target)
    except Exception:
        # Any uncertainty, including quota or billing error, stops further use today.
        block(today)
        raise ValueError("Génération externe non confirmée ; fournisseur bloqué aujourd'hui, aucun renvoi ni repli payant.") from None
