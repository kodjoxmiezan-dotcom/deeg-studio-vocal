import activites_structurees as act
import export_lecon as export
import parcours_apprenant as learn
import scenarisation_pedagogique as s
import planificateur_ia as planner

def installer(gr):
    with gr.Tab("Leçons hors connexion",id="lecon-export"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Une leçon à emporter.</h2><p>Vidéos, traces écrites et exercices corrigés accessibles sans connexion.</p></div>')
        project=gr.Dropdown([],label="Projet validé")
        release=gr.Dropdown([],label="Parcours apprenant approuvé")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=[(r["title"],r["project"]) for r in s.model_library()]),outputs=project,api_visibility="private")
        project.change(lambda k:gr.update(choices=learn.choices(k),value=None),project,release,api_visibility="private")
        gr.Markdown("### Activités complémentaires (facultatives)\nAppariements, classement dans un ordre et phrases à compléter.")
        model=gr.Dropdown([],label="Modèle IA local")
        def models():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Actualiser les modèles").click(models,outputs=model,api_visibility="private")
        count=gr.Slider(2,8,value=3,step=1,label="Nombre d’activités")
        draft=gr.Code(language="json",label="Activités et corrigés à examiner",lines=15)
        approved=gr.Checkbox(value=False,label="J’ai vérifié chaque réponse et son feedback.")
        bank=gr.Textbox(label="Banque complémentaire approuvée (facultatif)",interactive=False)
        def generate(k,m,n):return act.generate(k,m,n),False,""
        gr.Button("Proposer les activités").click(generate,[project,model,count],[draft,approved,bank],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Button("Approuver les activités").click(act.approve,[project,draft,approved],bank,api_visibility="private")
        project.change(lambda:("",False,""),outputs=[draft,approved,bank],api_visibility="private")
        gr.Button("Exporter sans activités complémentaires").click(lambda:"",outputs=bank,api_visibility="private")
        gr.Markdown("### Diffusion\nLe dossier ZIP comprend le lecteur vidéo et les exercices prévalidés, avec feedback et bilan. Décompressez-le, puis ouvrez index.html. Le tutorat IA personnalisé reste dans le studio. Aucun serveur ni connexion nécessaire au paquet.")
        consent=gr.Checkbox(value=False,label="J’autorise la diffusion des vidéos, traces écrites et corrigés de cette version.")
        file=gr.File(label="Leçon interactive ZIP",interactive=False)
        gr.Button("Créer le dossier de leçon",variant="primary").click(export.export,[project,release,bank,consent],file,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
