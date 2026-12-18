"""Onglet Pocket TTS d'Éboulé Studio. L'environnement Chatterbox est préservé."""
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT=Path(__file__).resolve().parents[1]
ENV=ROOT/".venv-pocket"
PY=ENV/("Scripts/python.exe" if os.name=="nt" else "bin/python")
UV=ROOT/"runtime"/"bin"/("uv.exe" if os.name=="nt" else "uv")
WORKER=Path(__file__).with_name("pocket_worker.py")
DEFAULT_PLAN=ROOT/"pocket_seance01.json"
OUT=ROOT/"sorties-video-local"/"PocketTTS"
LANGS={"Rapide – français":"french","Qualité – français 24 couches (aperçu)":"french_24l"}

def env_for(*,offline,token=None):
    e=dict(os.environ)
    e.pop("HF_TOKEN",None)
    e["HF_HOME"]=str(ROOT/"cache"/"pocket-hf")
    e["HF_HUB_DISABLE_TELEMETRY"]="1"
    e["HF_HUB_OFFLINE"]="1" if offline else "0"
    e["TRANSFORMERS_OFFLINE"]="1" if offline else "0"
    e["PATH"]=str(ROOT/"runtime"/"bin")+os.pathsep+e.get("PATH","")
    if token and not offline: e["HF_TOKEN"]=token
    return e

def run(cmd,env,timeout=3600):
    result=subprocess.run([str(x) for x in cmd],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,encoding="utf-8",errors="replace",timeout=timeout)
    msg=result.stdout or ""
    secret=env.get("HF_TOKEN")
    if secret: msg=msg.replace(secret,"[masqué]")
    if result.returncode: raise RuntimeError(msg[-5000:] or f"Code de sortie {result.returncode}")
    return msg[-5000:]

def install():
    if not UV.is_file(): raise RuntimeError("uv du Studio introuvable. Le socle graphique doit être installé.")
    e=env_for(offline=False)
    if not PY.is_file(): run([UV,"venv","--python",sys.executable,ENV],e)
    run([UV,"pip","install","--python",PY,"--index-url","https://download.pytorch.org/whl/cpu","torch==2.6.0"],e)
    return run([UV,"pip","install","--python",PY,"--index-url","https://pypi.org/simple","pocket-tts==4.0.1"],e)+"\nDépendances Pocket installées séparément."

def prepare(label,token,confirm):
    if not confirm: raise ValueError("Confirmez le téléchargement des poids.")
    if not PY.is_file(): raise RuntimeError("Installez d'abord le moteur Pocket.")
    return run([PY,WORKER,"prepare","--language",LANGS[label]],env_for(offline=False,token=(token or "").strip()))

def generate(label,style,plan,consent,full,approved):
    if not consent: raise PermissionError("Autorisez l'utilisation de votre voix personnelle.")
    if full and not approved: raise PermissionError("Validez l'essai à l'écoute avant le lot complet.")
    if not PY.is_file(): raise RuntimeError("Installez et préparez le moteur Pocket.")
    import voix_privee
    ref=Path(voix_privee.preferred(style)).resolve()
    if not ref.is_file(): raise ValueError("Référence personnelle absente.")
    plan=Path(plan) if plan else DEFAULT_PLAN
    if not plan.is_file(): raise ValueError("Importez le plan JSON V8.3.")
    language=LANGS[label]
    out=OUT/(time.strftime("%Y%m%d-%H%M%S")+"-"+language+"-"+uuid.uuid4().hex[:6])
    OUT.mkdir(parents=True,exist_ok=True)
    log=run([PY,WORKER,"full" if full else "pilot","--language",language,"--ref",ref,"--plan",plan,"--out",out],
            env_for(offline=True),timeout=7200)
    wavs=sorted(out.glob("VOIX_*.wav"))
    if not wavs: raise RuntimeError("Aucun WAV généré.")
    from zipfile import ZipFile, ZIP_DEFLATED
    archive=out/"lot_pistes.zip"
    with ZipFile(archive,"w",ZIP_DEFLATED) as z:
        for f in wavs+[out/"rapport.json"]: z.write(f,f.name)
    return log+"\nDossier : "+str(out),str(wavs[0]),[str(archive),str(out/"rapport.json")]+[str(x) for x in wavs]

def installer(gr):
    with gr.Tab("Pocket TTS",id="pocket-tts"):
        gr.Markdown("## Pocket TTS — voix personnelle française\nMoteur CPU séparé, sans modification de Chatterbox. La ressemblance et l'accent doivent être validés à l'écoute.")
        gr.Markdown("### 1. Mise en service")
        install_btn=gr.Button("Installer le moteur (environnement isolé)",variant="primary")
        label=gr.Radio(list(LANGS),value=list(LANGS)[0],label="Modèle français")
        gr.Markdown("Le modèle de reproduction vocale nécessite un accès gratuit autorisé : [Kyutai sur Hugging Face](https://huggingface.co/kyutai/pocket-tts). Acceptez ses conditions, puis créez un [jeton de lecture](https://huggingface.co/settings/tokens). Le jeton n'est utilisé que pour le téléchargement local.")
        token=gr.Textbox(type="password",label="Jeton Hugging Face (lecture, non enregistré)",max_lines=1)
        confirm=gr.Checkbox(label="J'autorise le téléchargement des poids Kyutai.",value=False)
        prep=gr.Button("Télécharger et vérifier le modèle")
        status=gr.Textbox(label="Rapport",lines=8,interactive=False)
        gr.Markdown("### 2. Qualification sur la séance de philosophie")
        style=gr.Radio([("Calme et posée","calme"),("Animateur","animation")],value="calme",label="Ma voix")
        plan=gr.File(label="Plan JSON de séance (facultatif si V8.3 fourni)",file_types=[".json"],type="filepath")
        consent=gr.Checkbox(label="J'autorise l'utilisation locale de ma propre voix.",value=False)
        pilot=gr.Button("Produire les trois pistes d'essai",variant="primary")
        approved=gr.Checkbox(label="J'ai écouté et validé le timbre, l'accent, la diction et le débit pour le modèle choisi.",value=False)
        full=gr.Button("Produire toutes les répliques du professeur")
        audio=gr.Audio(label="Écouter la première piste",interactive=False)
        files=gr.File(label="Pistes WAV et rapport de vitesse",file_count="multiple",interactive=False)
        def on_install():
            try: return install()
            except Exception as ex: return "ÉCHEC : "+str(ex)
        def on_prepare(l,t,c):
            try: return prepare(l,t,c),""
            except Exception as ex: return "ÉCHEC : "+str(ex),""
        def on_generate(l,s,p,c,a,mode):
            try: return generate(l,s,p,c,mode,a),False
            except Exception as ex: raise gr.Error("ÉCHEC : "+str(ex)) from None
        def pilot_call(l,s,p,c,a):
            results,_=on_generate(l,s,p,c,a,False); return (*results,False)
        def full_call(l,s,p,c,a):
            results,_=on_generate(l,s,p,c,a,True); return results
        install_btn.click(on_install,outputs=status,api_visibility="private",concurrency_id="pocket-local",concurrency_limit=1)
        prep.click(on_prepare,[label,token,confirm],[status,token],api_visibility="private",concurrency_id="pocket-local",concurrency_limit=1)
        pilot.click(pilot_call,[label,style,plan,consent,approved],[status,audio,files,approved],api_visibility="private",concurrency_id="pocket-local",concurrency_limit=1)
        full.click(full_call,[label,style,plan,consent,approved],[status,audio,files],api_visibility="private",concurrency_id="pocket-local",concurrency_limit=1)
        for component in (label,style,plan):
            component.change(lambda:False,outputs=approved,api_visibility="private",queue=False)
