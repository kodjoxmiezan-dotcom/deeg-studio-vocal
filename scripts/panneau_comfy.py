"""Commandes communes des modèles installés dans ComfyUI."""
import comfy_studio as c


def installer(gr):
    with gr.Tab("Génération IA",id="comfy"):
        gr.Markdown("### Génération IA mutualisée · ComfyUI\n"
                    "Utilisez un profil de confiance installé sur votre ordinateur ou serveur. "
                    "Les nœuds personnalisés peuvent communiquer avec Internet : vérifiez leur provenance.")
        mode=gr.Radio(["Local","Serveur privé"],value="Local",label="Moteur")
        with gr.Row():
            profile=gr.Dropdown(c.profiles(),label="Profil installé",interactive=True)
            reload=gr.Button("Actualiser les profils")
            ace=gr.Button("Ajouter le profil ACE-Step")
        gr.Markdown("Le dossier local des profils est décrit dans GUIDE_COMFY.md. "
                    "Aucun modèle ni nœud n'est téléchargé automatiquement.")
        prompt=gr.Textbox(label="Description",lines=3,max_length=2000)
        reference=gr.File(label="Image de référence (profil compatible)",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        lyrics=gr.Textbox(label="Paroles (si le profil les utilise)",lines=4,max_length=10000)
        with gr.Row():
            seed=gr.Number(value=42,precision=0,minimum=0,maximum=4294967295,label="Graine")
            duration=gr.Slider(1,300,value=30,step=1,label="Durée (si le profil l’utilise)")
        consent=gr.Checkbox(value=False,label="J’autorise l’exécution du profil de confiance et les frais éventuels du serveur.")
        with gr.Row():
            health=gr.Button("Vérifier le moteur")
            check_profile=gr.Button("Vérifier les nœuds du profil")
            submit=gr.Button("Lancer la génération",variant="primary")
        diagnostic=gr.JSON(label="Diagnostic")
        with gr.Row():
            job=gr.Dropdown(c.jobs(),label="Productions enregistrées",interactive=True)
            refresh=gr.Button("Actualiser les productions")
            collect=gr.Button("Vérifier et récupérer")
        status=gr.Textbox(label="État",interactive=False)
        files=gr.File(label="Résultats dans Mes créations",file_count="multiple",interactive=False)
        def launch(*args):
            try:
                key=c.submit(*args)
                return gr.update(choices=c.jobs(),value=key),"Production soumise. Consultez son état sans la relancer.",False
            except (OSError,ValueError,KeyError,TypeError) as exc:
                return gr.update(choices=c.jobs()),str(exc),False
        def verify(m,ok):
            try:
                return c.health(m,ok)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                return {"etat":"non disponible","detail":type(exc).__name__}
        def check(name,m,ok):
            try:
                return c.validate_profile(name,m,ok)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                return {"etat":"profil non vérifié","detail":str(exc)}
        def fetch(key,ok):
            try:
                text,paths=c.collect(key,ok)
                return text,paths,False
            except (OSError,ValueError,KeyError,TypeError) as exc:
                return str(exc),[],False
        def add_ace():
            name=c.install_ace()
            return gr.update(choices=c.profiles(),value=name)
        ace.click(add_ace,outputs=profile,api_visibility="private")
        reload.click(lambda:gr.update(choices=c.profiles()),outputs=profile,api_visibility="private")
        refresh.click(lambda:gr.update(choices=c.jobs()),outputs=job,api_visibility="private")
        health.click(verify,[mode,consent],diagnostic,api_visibility="private")
        check_profile.click(check,[profile,mode,consent],diagnostic,api_visibility="private")
        submit.click(launch,[profile,mode,prompt,lyrics,seed,duration,consent,reference],[job,status,consent],
                     api_visibility="private",concurrency_id="comfy",concurrency_limit=1,trigger_mode="once")
        collect.click(fetch,[job,consent],[status,files,consent],api_visibility="private",
                      concurrency_id="comfy",concurrency_limit=1,trigger_mode="once")
