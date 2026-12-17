"""Paquet HTML hors connexion, sans serveur ni IA distante."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import hashlib
import creation as c
import parcours_apprenant as learn
import exercices_pedagogiques as ex
import activites_structurees as act
import scenarisation_pedagogique as s
import projets_montage as pm

def export(key,release,extra,consent):
    if consent is not True:raise ValueError("Autorisez la diffusion des vidéos et du contenu approuvé.")
    r=learn.load(key,release);fiche=s.approved(key)
    data={"title":r["title"],"discipline":r["discipline"],"level":r["level"],
          "phases":[],"quiz":ex.load(key,r["bank"])["exercices"],
          "activities":act.load(key,extra) if extra else []}
    files=[]
    for v in r["phases"]:
        path=Path(pm.resolve_asset(v["asset"]));name="media/phase-"+str(v["phase"])+".mp4"
        files.append((path,name,v["asset"].split(".")[0]))
        data["phases"].append({"title":v["title"],"src":name,"illustrated":v["illustrated"],
          "trace":fiche["approved"]["phases"][v["phase"]-1]["trace_ecrite"]})
    if sum(p.stat().st_size for p,_,_ in files)>2*1024**3:raise ValueError("Paquet limité à 2 Gio.")
    out=c.destination("lecon-interactive","zip")
    try:
        with ZipFile(out,"x",compression=ZIP_STORED) as z:
            for path,name,expected in files:
                h=hashlib.sha256()
                with path.open("rb") as src,z.open(name,"w",force_zip64=True) as dest:
                    for block in iter(lambda:src.read(1024*1024),b""):
                        h.update(block);dest.write(block)
                if h.hexdigest()!=expected:raise ValueError("Média modifié durant l'export.")
            z.writestr("index.html",HTML)
            z.writestr("style.css",CSS)
            z.writestr("app.js",JS)
            z.writestr("data.js","window.LECON="+json.dumps(data,ensure_ascii=True)+";\n")
            z.writestr("LISEZ-MOI.txt","Décompressez le dossier entier puis ouvrez index.html. Les vidéos et exercices fonctionnent hors connexion. Le tuteur IA local reste dans Éboulé Studio. Aucune note certificative. Les corrigés sont inclus. Ne partagez qu'avec autorisation.\n")
        return str(out)
    except BaseException:
        out.unlink(missing_ok=True);raise

HTML="""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' file:; style-src 'self' file:; media-src 'self' file:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"><title>Éboulé Classe IA</title><link rel="stylesheet" href="style.css"></head><body><header><small>ÉBOULÉ CLASSE IA · LEÇON HORS CONNEXION</small><h1 id="title"></h1><p id="meta"></p></header><main><section><h2>Je découvre</h2><label for="phase">Séquence</label><select id="phase"></select><video id="video" controls preload="metadata" playsinline></video><p id="nature"></p><h3>Je retiens</h3><p id="trace"></p></section><section><h2>Je m'exerce</h2><p id="progress" aria-live="polite"></p><h3 id="question"></h3><div id="answers"></div><button id="check">Vérifier</button><div id="feedback" role="status"></div><button id="next" hidden>Exercice suivant</button><button id="restart" hidden>Recommencer</button></section><p class="note">Le tuteur IA personnalisé est disponible dans le studio. Ce dossier contient des vidéos et des corrections prévalidées, pas un moteur IA.</p></main><script src="data.js"></script><script src="app.js"></script></body></html>"""
CSS="""*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,sans-serif;background:#f3f6f4;color:#17332f}header{background:#123b3b;color:#fff;padding:24px max(20px,calc((100% - 900px)/2));}header small{color:#efc894;letter-spacing:1px}h1{line-height:1.15}main{max-width:900px;margin:auto;padding:16px}section{background:#fff;border:1px solid #d8e3dc;border-radius:14px;padding:20px;margin-bottom:16px}video{display:block;width:100%;background:#172c28;margin:14px 0}select,button{font:inherit;max-width:100%;padding:10px;border:1px solid #9caaa4;border-radius:7px}button{background:#145b4e;color:#fff;cursor:pointer;margin:12px 8px 0 0}button:disabled{opacity:.6;cursor:default}label{display:block;margin:10px 0}#answers label{border:1px solid #ddd;border-radius:7px;padding:9px}#answers select{display:block;width:100%;margin-top:6px}#feedback{white-space:pre-wrap;padding-top:12px}#trace{white-space:pre-wrap}.note{font-size:.9rem;color:#52655e}[hidden]{display:none!important}"""
JS="""'use strict';
const d=window.LECON, $=id=>document.getElementById(id);
function node(tag,value){const e=document.createElement(tag);e.textContent=value;return e}
$('title').textContent=d.title;$('meta').textContent=d.discipline+' · '+d.level;
d.phases.forEach((p,i)=>{const o=node('option',p.title);o.value=i;$('phase').append(o)});
function phase(){const p=d.phases[Number($('phase').value)];$('video').src=p.src;$('trace').textContent=p.trace;$('nature').textContent=p.illustrated?'Support illustré inclus.':'Plans d’activité importés.'}
$('phase').onchange=phase;phase();
const all=[...d.quiz,...d.activities];let pos=0,score=0,locked=false,controls=[];
function shuffle(a){const x=[...a];for(let i=x.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[x[i],x[j]]=[x[j],x[i]]}return x}
function show(){locked=false;controls=[];$('answers').replaceChildren();$('feedback').textContent='';$('check').hidden=false;$('check').disabled=false;$('next').hidden=true;$('restart').hidden=true;$('progress').textContent='Activité '+(pos+1)+' / '+all.length;const x=all[pos];$('question').textContent=x.question;
if(x.options){shuffle(x.options).forEach(v=>{const l=node('label','');const input=document.createElement('input');input.type='radio';input.name='answer';input.value=v;l.append(input,document.createTextNode(' '+v));$('answers').append(l);controls.push(input)})}
else {const choices=shuffle(x.reponses);const rows=x.type==='ordre'?x.items.map((_,i)=>'Position '+(i+1)):x.items;rows.forEach(v=>{const l=node('label',v),sel=document.createElement('select'),empty=node('option','Choisir');empty.value='';sel.append(empty);choices.forEach(a=>{const o=node('option',a);o.value=a;sel.append(o)});l.append(sel);$('answers').append(l);controls.push(sel)})}}
$('check').onclick=()=>{if(locked)return;const x=all[pos];let ok=false;if(x.options){const v=controls.find(c=>c.checked);if(!v){$('feedback').textContent='Choisissez une réponse.';return}ok=v.value===x.options[x.correct]}else{if(controls.some(c=>!c.value)){ $('feedback').textContent='Complétez toutes les réponses.';return}ok=controls.every((c,i)=>c.value===x.reponses[i])}locked=true;score+=Number(ok);controls.forEach(c=>c.disabled=true);$('check').disabled=true;$('feedback').textContent=(ok?'Bonne réponse.':'Réponse à revoir.')+'\\n'+x.feedback+'\\nRéponse attendue : '+(x.options?x.options[x.correct]:x.reponses.join(' · '))+'\\nCours : '+x.extrait_cours;$('next').textContent=pos===all.length-1?'Voir mon bilan':'Exercice suivant';$('next').hidden=false};
$('next').onclick=()=>{if(!locked)return;pos++;if(pos<all.length){show();return}$('answers').replaceChildren();$('question').textContent='Bilan indicatif : '+score+' / '+all.length;$('progress').textContent='Activité terminée';$('feedback').textContent='Reprenez les explications des exercices à revoir.';$('check').hidden=true;$('next').hidden=true;$('restart').hidden=false};
$('restart').onclick=()=>{pos=0;score=0;show()};show();"""
