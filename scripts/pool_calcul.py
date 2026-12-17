"""Pool de serveurs image privés. Un calcul par endpoint, réservations durables.
Aucun fournisseur facturable ni découverte réseau intrusive.
"""
import json
import os
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from contextlib import contextmanager
from urllib.parse import urlsplit
import creation as c
import serveur_hybride as remote

def nodes():
    path=os.getenv("EBOULE_POOL_CONFIG","")
    if not path:
        return {}
    file=Path(path)
    if file.stat().st_size>64*1024:
        raise ValueError("Configuration trop volumineuse.")
    raw=json.loads(file.read_text(encoding="utf8"))
    if not isinstance(raw,list) or len(raw)>8:
        raise ValueError("Huit serveurs privés maximum.")
    result={}; seen=set()
    for row in raw:
        name=row["name"]
        if not isinstance(name,str) or not 1<=len(name)<=60 or name in result:
            raise ValueError("Nom de machine invalide ou dupliqué.")
        endpoint=remote.config((row["url"],row["token"]))
        u=urlsplit(endpoint[0])
        key=f"{u.scheme}://{u.hostname.lower()}:{u.port or (443 if u.scheme=='https' else 80)}"
        if key in seen:
            raise ValueError("Adresse de machine dupliquée.")
        seen.add(key)
        result[name]={"endpoint":endpoint,"key":key}
    return result

@contextmanager
def db():
    folder=c.OUT.parent/"ressources-calcul"
    folder.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(folder/"pool.sqlite3",timeout=15,isolation_level=None)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS busy (endpoint TEXT PRIMARY KEY, state TEXT, started REAL)")
        con.execute("CREATE TABLE IF NOT EXISTS perf (endpoint TEXT, seconds REAL, ts REAL)")
        yield con
    finally:con.close()

def reserve(key):
    with db() as con:
        cur=con.execute("INSERT OR IGNORE INTO busy VALUES(?, 'running', ?)",(key,time.time()))
        return cur.rowcount==1

def finish(key,ok,seconds=0):
    with db() as con:
        if ok:
            con.execute("BEGIN IMMEDIATE")
            try:
                con.execute("INSERT INTO perf VALUES(?,?,?)",(key,seconds,time.time()))
                con.execute("DELETE FROM busy WHERE endpoint=?",(key,))
                con.commit()
            except BaseException:con.rollback();raise
        else:
            con.execute("UPDATE busy SET state='uncertain' WHERE endpoint=?",(key,))

def release(name,confirmed):
    if not confirmed:
        raise ValueError("Confirmez que l'ancien calcul est terminé et le serveur disponible.")
    key=nodes()[name]["key"]
    with db() as con:
        # No release of a live running task; restart recovery of running rows
        # requires a separate explicit operator action.
        cur=con.execute("DELETE FROM busy WHERE endpoint=? AND state='uncertain'",(key,))
    return "Réservation incertaine retirée." if cur.rowcount else "Aucune réservation incertaine."

def recover(name,confirmed):
    if not confirmed:
        raise ValueError("Vérifiez l'arrêt de l'ancien processus et de son calcul distant.")
    key=nodes()[name]["key"]
    with db() as con:
        con.execute("UPDATE busy SET state='uncertain' WHERE endpoint=? AND state='running'",(key,))
    return "Réservation à réconcilier ; retirez-la après contrôle."

def status(consent=False):
    if not consent:
        raise ValueError("Autorisez les diagnostics des serveurs configurés.")
    configured=nodes()
    with db() as con:
        busy=dict(con.execute("SELECT endpoint,state FROM busy"))
        perf={k:(n,avg) for k,n,avg in con.execute("SELECT endpoint,count(*),avg(seconds) FROM perf GROUP BY endpoint")}
    def check(item):
        name,node=item;key=node["key"]
        row={"name":name,"reservation":busy.get(key),"ready":False}
        n,avg=perf.get(key,(0,None))
        row.update(samples=n,mean_seconds=round(avg,2) if avg is not None else None)
        # Do not probe a busy single-threaded worker.
        if row["reservation"]:return row
        try:
            h=remote.health(True,node["endpoint"])
            row["gpu"]=h.get("gpu",[])
            row["ready"]=bool(h.get("image_modele_installe") and row["gpu"])
        except (OSError,ValueError,TypeError,KeyError):row["error"]="Diagnostic non confirmé."
        return row
    with ThreadPoolExecutor(max_workers=max(1,len(configured))) as pool:
        return list(pool.map(check,configured.items()))

def batch(prompts,seed,consent):
    if not consent:
        raise ValueError("Autorisez l'envoi des descriptions aux serveurs privés configurés.")
    if not isinstance(prompts,list) or not 1<=len(prompts)<=24 or any(not isinstance(p,str) or not 1<=len(p.strip())<=500 for p in prompts):
        raise ValueError("1 à 24 descriptions, 500 caractères maximum chacune.")
    if type(seed) is not int or not 0<=seed<=999999-len(prompts):
        raise ValueError("Graine invalide.")
    configured=nodes()
    ready=[r for r in status(True) if r["ready"]]
    ready.sort(key=lambda r:(r["mean_seconds"] is None,r["mean_seconds"] or 0,r["name"]))
    selected=[]
    for row in ready:
        node=configured[row["name"]]
        if reserve(node["key"]):selected.append((row["name"],node))
        if len(selected)>=len(prompts):break
    if not selected:
        raise ValueError("Aucun serveur privé disponible.")
    # One thread per reserved server, successive tasks on each. No automatic
    # retry or fallback if a remote submission has an uncertain outcome.
    def work(pair):
        index,(name,node)=pair;key=node["key"];results=[]
        try:
            for i in range(index,len(prompts),len(selected)):
                started=time.monotonic()
                im=remote.image(prompts[i],seed+i,True,node["endpoint"])
                target=c.destination("image-pool","png")
                im.save(target)
                elapsed=time.monotonic()-started
                with db() as con:
                    con.execute("INSERT INTO perf VALUES(?,?,?)",(key,elapsed,time.time()))
                results.append({"index":i,"machine":name,"file":str(target),"seconds":round(elapsed,2)})
            with db() as con:con.execute("DELETE FROM busy WHERE endpoint=?",(key,))
        except Exception as exc:
            finish(key,False)
            done={x["index"] for x in results}
            results.extend({"index":i,"machine":name,"error":"Calcul non confirmé : "+type(exc).__name__}
                           for i in range(index,len(prompts),len(selected)) if i not in done)
        return results
    with ThreadPoolExecutor(max_workers=len(selected)) as pool:
        rows=[row for group in pool.map(work,enumerate(selected)) for row in group]
    return sorted(rows,key=lambda x:x["index"])
