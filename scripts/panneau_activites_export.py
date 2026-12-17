import activites_classe as act
import scenarisation_pedagogique as s
import parcours_apprenant as learn
import exercices_complementaires as ex
import export_lecon_reflexion as export
import planificateur_ia as planner

def installer(gr):
    with gr.Tab("Plans collectifs et réflexion",id="activites-export"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Une leçon à partager.</h2><p>Préparez les activités filmées et exportez un parcours interactif approuvé.</p></div>')
        project=gr.Dropdown([],label="Projet pédagogique validé")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=[(x["title"],x["project"]) for x in s.model_library()]),outputs=project,api_visibility="private")
        gr.Markdown("### 1 · Animer une activité de classe\nProfil image-vers-vidéo local, déclaré classroom, et image de scène autorisée déjà composée. Aucune génération automatique de décor ou de portrait.")
        story=gr.Textbox(label="Storyboard validé")
        shot=gr.Dropdown([],label="Plan non parlé")
        def shots(k,b):
            x=s.read_storyboard(k,b)
            return gr.update(choices=[(f"{v['id']} · {v['action']} ({v['frames']/25:.1f} s)",v["id"]) for v in x["shots"] if v["kind"]!="parole"],value=None)
        gr.Button("Afficher les plans d'activité").click(shots,[project,story],shot,api_visibility="private")
        reference=gr.Image(type="filepath",label="Référence de scène complète")
        profile=gr.Dropdown([],label="Profil vidéo local")
        gr.Button("Détecter les profils").click(lambda:gr.update(choices=act.profiles()),outputs=profile,api_visibility="private")
        consent=gr.Checkbox(value=False,label="Confirmer les droits et autoriser le calcul local.")
        job=gr.Textbox(label="Identifiant de la mission (conserver pour reprise)")
        gr.Button("Préparer une mission").click(act.create,[project,story,shot,reference,profile,consent],job,api_visibility="private")
        status=gr.JSON(label="Suivi")
        video=gr.Video(label="Plan d'activité à visionner",interactive=False)
        gr.Button("Lancer ou récupérer le plan").click(act.advance,[project,job,consent],[status,video],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1,trigger_mode="once")
        approved=gr.Checkbox(value=False,label="J'ai vérifié visuellement les gestes, personnes, tenues et décor.")
        file=gr.File(label="Plan approuvé à joindre au montage",interactive=False)
        gr.Button("Approuver le plan").click(act.approve,[project,job,approved],file,api_visibility="private")
        gr.Markdown("### 2 · Enrichir les exercices\nAppariements, classement, texte à compléter, réflexion. Les solutions et feedbacks doivent être validés.")
        model=gr.Dropdown([],label="Agent local")
        def models():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Actualiser les agents").click(models,outputs=model,api_visibility="private")
        count=gr.Slider(2,12,value=4,step=1,label="Nombre d'exercices complémentaires")
        raw=gr.Code(language="json",label="Exercices à corriger et vérifier")
        ok=gr.Checkbox(value=False,label="Je valide les exercices, réponses et explications.")
        bank=gr.Textbox(label="Banque complémentaire validée (facultative pour l'export)")
        gr.Button("Proposer les exercices").click(lambda k,m,n:(ex.generate(k,m,n),False,""),[project,model,count],[raw,ok,bank],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Button("Valider les exercices complémentaires").click(ex.approve,[project,raw,ok],bank,api_visibility="private")
        gr.Markdown("### 3 · Exporter la leçon avec réflexion libre\nZIP à extraire intégralement, puis ouvrir index.html. Vidéos, traces écrites, exercices et corrigés ; pas de tuteur génératif embarqué.")
        release=gr.Dropdown([],label="Parcours approuvé dans Espace apprenant")
        gr.Button("Actualiser les parcours").click(lambda k:gr.update(choices=learn.choices(k),value=None),project,release,api_visibility="private")
        rights=gr.Checkbox(value=False,label="Je confirme les droits de diffusion de tous les contenus.")
        result=gr.File(label="Leçon interactive hors connexion",interactive=False)
        gr.Button("Exporter la leçon",variant="primary").click(export.export,[project,release,bank,rights],result,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        project.change(lambda:("",gr.update(choices=[],value=None),"",False,None,None,"",False,"",gr.update(choices=[],value=None),False,None),outputs=[story,shot,job,consent,video,file,raw,ok,bank,release,rights,result],api_visibility="private")
