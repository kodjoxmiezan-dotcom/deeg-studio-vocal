"""File locale durable pour les réalisateurs créatif et cinéma.
Un seul travail lourd actif dans cette file. Aucun nouveau POST en cas de doute.
"""
import sqlite3
import time
import threading
from contextlib import contextmanager
from pathlib import Path
import creation as c
import missions_creatives as creative
import cinema_agents as cinema

KINDS={"creative":creative,"cinema":cinema}
LOCK=threading.Lock()
THREAD=None
STOP=threading.Event()

def db_path():
    return c.OUT.parent/"file-missions"/"queue.sqlite3"

@contextmanager
def db():
    path=db_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(path,timeout=15,isolation_level=None)
    con.row_factory=sqlite3.Row
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS queue (
          id INTEGER PRIMARY KEY, kind TEXT NOT NULL, mission TEXT NOT NULL,
          state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
          ready REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
          detail TEXT NOT NULL DEFAULT '', UNIQUE(kind,mission))""")
        yield con
    finally:
        con.close()

def module(kind):
    if kind not in KINDS:
        raise ValueError("Type de mission inconnu.")
    return KINDS[kind]

def enqueue(kind,key):
    rec=module(kind).read(key)
    if rec.get("state") not in ("prepare","attente"):
        raise ValueError("Seules les missions préparées ou en attente peuvent rejoindre la file.")
    now=time.time()
    with db() as con:
        con.execute("INSERT OR IGNORE INTO queue(kind,mission,state,created,updated,ready) VALUES(?,?,?,?,?,?)",
                    (kind,key,"queued",now,now,now))
        row=con.execute("SELECT * FROM queue WHERE kind=? AND mission=?",(kind,key)).fetchone()
        return dict(row)

def rows():
    with db() as con:
        return [dict(x) for x in con.execute("SELECT * FROM queue ORDER BY id DESC LIMIT 200")]

def owns(kind,key):
    with db() as con:
        row=con.execute("SELECT state FROM queue WHERE kind=? AND mission=?",(kind,key)).fetchone()
        return bool(row and row["state"] in ("queued","running","waiting","blocked"))

def assert_manual(kind,key):
    if owns(kind,key):
        raise ValueError("Mission gérée par la file permanente. Utilisez l'atelier File de missions.")

def claim():
    now=time.time()
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        try:
            # An abandoned running row blocks the queue. Never assume a GPU job is dead.
            if con.execute("SELECT 1 FROM queue WHERE state IN ('running','blocked') LIMIT 1").fetchone():
                con.commit();return None
            row=con.execute("SELECT * FROM queue WHERE state='waiting' ORDER BY id LIMIT 1").fetchone()
            if row is not None and row["ready"]>now:
                con.commit();return None
            if row is None:
                row=con.execute("SELECT * FROM queue WHERE state='queued' AND ready<=? ORDER BY id LIMIT 1",(now,)).fetchone()
            if row is None:
                con.commit();return None
            con.execute("UPDATE queue SET state='running',updated=?,attempts=attempts+1 WHERE id=?",(now,row["id"]))
            con.commit()
            return dict(row)
        except BaseException:
            con.rollback();raise

def finish(row,state,detail="",delay=0):
    now=time.time()
    with db() as con:
        con.execute("UPDATE queue SET state=?,detail=?,updated=?,ready=? WHERE id=? AND state='running'",
                    (state,str(detail)[:500],now,now+delay,row["id"]))

def step():
    row=claim()
    if row is None:return False
    mod=module(row["kind"])
    try:
        rec=mod.read(row["mission"])
        state=rec.get("state")
        if state in ("a_valider","valide"):
            finish(row,"done")
            return True
        if state=="en_cours":
            finish(row,"blocked","Exécution précédente incertaine : vérifier le moteur avant reprise.")
            return True
        # An engine in 'attente' is polled via resume, reusing the saved job ID.
        if state=="attente":
            rec=mod.resume(row["mission"],True)
        elif state=="prepare":
            rec=mod.execute(row["mission"])
        else:
            finish(row,"blocked" if rec.get("jobs") else "failed",rec.get("error","État non relançable automatiquement."))
            return True
        state=rec.get("state")
        if state=="attente":
            finish(row,"waiting",rec.get("error","Calcul en cours."),delay=3)
        elif state in ("a_valider","valide"):
            finish(row,"done")
        else:
            # A failed mission with a submitted engine job may still occupy the GPU.
            finish(row,"blocked" if rec.get("jobs") else "failed",rec.get("error","Échec de la mission."))
    except Exception as exc:
        # The task may be executing on an external engine; do not issue another job.
        finish(row,"blocked",str(exc))
    return True

def release_after_check(row_id,confirmed):
    """Manual reconciliation only: do not retry an unknown remote submission."""
    if not confirmed:
        raise ValueError("Vérifiez l'arrêt de l'ancien worker et l'état des moteurs.")
    with LOCK:
        if THREAD is not None and THREAD.is_alive():
            raise ValueError("Arrêtez d'abord le worker local.")
        with db() as con:
            con.execute("BEGIN IMMEDIATE")
            try:
                row=con.execute("SELECT * FROM queue WHERE id=?",(int(row_id),)).fetchone()
                if not row or row["state"] not in ("running","blocked"):
                    raise ValueError("Aucune tâche bloquée à réconcilier.")
                rec=module(row["kind"]).read(row["mission"])
                if rec.get("state") not in ("attente","prepare","a_valider","valide"):
                    raise ValueError("État incertain : réconciliez la mission et ses jobs dans l'atelier d'origine avant reprise.")
                state="done" if rec["state"] in ("a_valider","valide") else ("waiting" if rec["state"]=="attente" else "queued")
                now=time.time()
                con.execute("UPDATE queue SET state=?,updated=?,ready=?,detail='' WHERE id=?",(state,now,now,row["id"]))
                con.commit()
            except BaseException:
                con.rollback();raise
    return "File réconciliée."

def abandon(row_id,confirmed):
    if not confirmed:
        raise ValueError("Confirmez que les calculs externes sont terminés ou arrêtés avant abandon.")
    with LOCK:
        if THREAD is not None and THREAD.is_alive():
            raise ValueError("Arrêtez d'abord le worker local.")
        with db() as con:
            row=con.execute("SELECT * FROM queue WHERE id=?",(int(row_id),)).fetchone()
            if not row or row["state"] not in ("queued","waiting","blocked","running","failed"):
                raise ValueError("Tâche non abandonnable.")
            con.execute("UPDATE queue SET state='abandoned',updated=?,detail=? WHERE id=?",
                        (time.time(),"Abandon confirmé après contrôle des moteurs ; aucune annulation envoyée.",int(row_id)))
    return "Mission retirée de la file. Aucun calcul externe n'est annulé."

def loop():
    while not STOP.is_set():
        try:
            worked=step()
        except Exception:
            worked=False
        if not worked:
            STOP.wait(2)

def start():
    global THREAD
    with LOCK:
        if THREAD is not None and THREAD.is_alive():
            return "Worker déjà actif."
        STOP.clear()
        THREAD=threading.Thread(target=loop,name="eboule-queue",daemon=True)
        THREAD.start()
    return "Worker local démarré ; la fenêtre du studio doit rester ouverte côté serveur."

def stop():
    STOP.set()
    return "Arrêt demandé après l'étape active. Les tâches restent enregistrées."

def status():
    with LOCK:
        return {"worker_local_actif":bool(THREAD and THREAD.is_alive()),"arret_demande":STOP.is_set(),"taches":rows()}
