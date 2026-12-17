import json
import directeur_pedagogique as director
import dossier_pedagogique as dossier
import studio_pedagogique as p

def installer(gr):
    with gr.Tab("Directeur pédagogique",id="directeur-pedagogique"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Confiez votre mission aux agents.</h2><p>Préparez la fiche, le scénario, les documents et les activités en conservant les validations pédagogiques.</p></div>')
        project=gr.Dropdown(p.projects(),label="Projet pédagogique")
        model=gr.Dropdown([],label="Agent IA local")
        refs=gr.Dropdown([],multiselect=True,label="Pièces complémentaires à exploiter")
        mission=gr.Dropdown([],label="Mission enregistrée")
        room=gr.Dropdown([("Décor à définir","")],value="",label="Salle de référence")
        def refresh(k):
            if not k:return gr.update(choices=[],value=[]),gr.update(choices=[],value=None),gr.update(choices=[("Décor à définir","")],value="")
            r=p.read(k)
            return gr.update(choices=[(v["name"]+" · "+v["role"],v["reference"]) for v in dossier.inventory(k)],value=[]),gr.update(choices=director.choices(k),value=None),gr.update(choices=[("Décor à définir",""),*[(v["name"],v["file"]) for v in r["sources"] if v["role"]=="salle_classe"]],value="")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=p.projects()),outputs=project,api_visibility="private")
        def engines():
            try:return gr.update(choices=p.planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Détecter les agents locaux").click(engines,outputs=model,api_visibility="private")
        project.change(refresh,project,[refs,mission,room],api_visibility="private")
        gr.Button("Actualiser le dossier").click(refresh,project,[refs,mission,room],api_visibility="private")
        brief=gr.Textbox(label="Mission confiée aux agents",lines=4,placeholder="Précisez le contenu, la démarche pédagogique et les livrables attendus.")
        consent=gr.Checkbox(value=False,label="Autoriser l'exploitation locale des pièces sélectionnées.")
        status=gr.Markdown("Aucune mission.")
        routing=gr.Dataframe(headers=["Pièce","Rôle","Utilisation"],datatype=["str","str","str"],interactive=False,wrap=True)
        def create(k,m,b,r,ok):
            job=director.create(k,m,b,r,ok)
            return gr.update(choices=director.choices(k),value=job),False
        gr.Button("Créer la mission",variant="primary").click(create,[project,model,brief,refs,consent],[mission,consent],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Markdown("### 1 · Étudier le modèle et valider les rubriques")
        rubrics=gr.Textbox(label="Rubriques dans l'ordre du modèle",lines=5)
        evidence=gr.JSON(label="Appuis dans le modèle")
        gr.Button("Analyser le modèle").click(director.analyze,[project,mission],[rubrics,evidence],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        rubric_ok=gr.Checkbox(value=False,label="Je valide l'ordre et les rubriques.")
        gr.Markdown("### 2 · Produire et vérifier la fiche")
        draft=gr.Code(language="json",label="Fiche et déroulement actif à vérifier",lines=16)
        preview=gr.Markdown("")
        def draft_fn(k,j,r,ok):
            raw=director.draft(k,j,r,ok);return raw,p.preview(raw),False
        gr.Button("Produire la fiche").click(draft_fn,[project,mission,rubrics,rubric_ok],[draft,preview,rubric_ok],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        fiche_ok=gr.Checkbox(value=False,label="Je valide la fiche et les réponses attendues.")
        def approve(k,j,raw,ok):
            x=director.approve(k,j,raw,ok);return x["state"],False
        gr.Button("Approuver la fiche").click(approve,[project,mission,draft,fiche_ok],[status,fiche_ok],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Markdown("### 3 · Préparer les livrables en une seule mission\nLes résultats intermédiaires sont enregistrés. En cas d'erreur, relancez avec les mêmes paramètres. Aucune génération de film n'est lancée ici.")
        teacher=gr.Radio(["Enseignant","Enseignante"],value="Enseignant",label="Rôle principal")
        pace=gr.Slider(90,180,value=125,step=5,label="Débit prévu (mots/minute)")
        thinking=gr.Slider(3,30,value=8,step=1,label="Temps de recherche (s)")
        count=gr.Slider(2,12,value=4,step=1,label="Nombre d'exercices par banque")
        prep_ok=gr.Checkbox(value=False,label="Autoriser la préparation des documents et activités.")
        story=gr.Dataframe(headers=["Plan","Intervenant","Action","Secondes","Texte"],interactive=False,wrap=True)
        word=gr.File(label="Fiche Word",interactive=False);pdf=gr.File(label="Fiche PDF",interactive=False)
        quiz=gr.Code(language="json",label="QCU et vrai/faux à vérifier")
        extra=gr.Code(language="json",label="Activités complémentaires à vérifier")
        def rows(raw):
            if not raw:return []
            return [[v["id"],v["role"],v["action"],v["frames"]/25,v["texte"]] for v in json.loads(raw)["shots"]]
        def prepare(*args):
            x=director.prepare(*args)
            return x["state"],rows(x["storyboard"]),*x["documents"],x["quiz"],x["extra"],False
        gr.Button("Préparer ou reprendre les livrables",variant="primary").click(prepare,[project,mission,teacher,room,pace,thinking,count,prep_ok],[status,story,word,pdf,quiz,extra,prep_ok],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        valid=gr.Checkbox(value=False,label="J'ai vérifié le storyboard, les questions, les réponses et les feedbacks.")
        result=gr.Textbox(label="Références validées pour les ateliers de production",lines=4,interactive=False)
        def identifiers(x):
            return "\n".join(x.get(k,"") for k in ("story_path","bank","extra_bank") if x.get(k))
        def finalize(k,j,q,e,ok):
            x=director.finalize(k,j,q,e,ok);return x["state"],identifiers(x),False
        gr.Button("Valider la préproduction").click(finalize,[project,mission,quiz,extra,valid],[status,result,valid],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        journal=gr.Textbox(label="Journal de mission",lines=5,interactive=False)
        def load(k,j):
            if not j:return "",[], "",None,"","",[],None,None,"","","","",False,False,False
            x=director.read(k,j);r=p.read(k);raw=json.dumps(r["approved"],ensure_ascii=False,indent=2) if r.get("approved") and x.get("fiche_sha256") else x.get("draft","")
            doc=x.get("documents",[None,None])
            return x["state"],[[v["nom"],v["role"],v["usage"]] for v in x["pieces"]],x.get("rubrics",""),x.get("evidence"),raw,p.preview(raw),rows(x.get("storyboard")),*doc,x.get("quiz",""),x.get("extra",""),identifiers(x),"\n".join(x["journal"]),False,False,False
        outputs=[status,routing,rubrics,evidence,draft,preview,story,word,pdf,quiz,extra,result,journal,rubric_ok,fiche_ok,valid]
        mission.change(load,[project,mission],outputs,api_visibility="private")
        gr.Button("Relire l’état de la mission").click(load,[project,mission],outputs,api_visibility="private")
        gr.Markdown("La préproduction validée n'est pas une capsule vidéo terminée. Les références médias, les voix, les plans, le montage et la qualification restent à vérifier dans les ateliers spécialisés.")
