"""Mission créative IA depuis un brief, sans service commercial."""
import missions_creatives as m
import planificateur_ia as p


def installer(gr):
    with gr.Tab("Réalisation autonome",id="creative"):
        gr.Markdown("### Du brief au clip\nOllama local + génération d'images + musique ComfyUI + animation facultative. "
                    "Les profils et modèles doivent être installés et vérifiés. Le chant utilise la voix du modèle musical, pas encore votre timbre. "
                    "Les contrôles actuels sont techniques, pas artistiques. Le mode sans profil vidéo produit un clip illustré.")
        brief=gr.Textbox(label="Votre mission",lines=5,max_length=5000)
        model=gr.Dropdown([],label="Scénariste Ollama local")
        image=gr.Dropdown(["SD-Turbo local",*m.profile_choices("image")],value="SD-Turbo local",label="Moteur image")
        music=gr.Dropdown(m.profile_choices("music"),label="Profil musical ComfyUI")
        video=gr.Dropdown([("Clip illustré",""),*[(x,x) for x in m.profile_choices("animation")]],value="",label="Animation image→vidéo")
        refresh=gr.Button("Détecter les moteurs installés")
        with gr.Row():
            strategy=gr.Radio(list(m.STRATEGIES),value="Équilibre",label="Stratégie")
            duration=gr.Slider(5,120,value=20,step=1,label="Durée finale (s)")
            chant=gr.Checkbox(value=True,label="Chanson avec paroles")
        compare=gr.Button("Comparer les stratégies et délais mesurés")
        estimates=gr.JSON(label="Estimations (si calibrées)")
        consent=gr.Checkbox(value=False,label="J'autorise les moteurs locaux de confiance et dispose des droits sur la production. Les profils ne doivent utiliser aucun service payant.")
        launch=gr.Button("Lancer la mission",variant="primary")
        job=gr.Dropdown(m.list_missions(),label="Missions enregistrées")
        reload=gr.Button("Actualiser les missions")
        inspect=gr.Button("Consulter")
        confirm=gr.Checkbox(value=False,label="Aucune autre exécution de cette mission n'est active")
        resume=gr.Button("Reprendre")
        approve=gr.Button("Valider le résultat")
        status=gr.JSON(label="Journal et contrôles")
        product=gr.Video(label="Clip à valider",interactive=False)
        def detect():
            try:
                names=p.models()
            except (ValueError,OSError,KeyError,TypeError):
                names=[]
            return (gr.update(choices=names),gr.update(choices=["SD-Turbo local",*m.profile_choices("image")]),
                    gr.update(choices=m.profile_choices("music")),gr.update(choices=[("Clip illustré",""),*[(x,x) for x in m.profile_choices("animation")]]))
        def show(r):
            return r,r.get("output")
        def run(*args):
            try:
                key=m.create(*args)
                r=m.execute(key)
                return gr.update(choices=m.list_missions(),value=key),*show(r)
            except (ValueError,OSError,KeyError,TypeError) as exc:
                raise gr.Error(str(exc)) from None
        refresh.click(detect,outputs=[model,image,music,video],api_visibility="private")
        compare.click(lambda d,i,a,v,l,s:{q:m.estimate(q,d,i,a,v,l,s) for q in m.STRATEGIES},
                      [duration,image,music,video,model,chant],estimates,api_visibility="private")
        launch.click(run,[brief,model,strategy,duration,chant,image,music,video,consent],
                     [job,status,product],concurrency_id="creative",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        reload.click(lambda:gr.update(choices=m.list_missions()),outputs=job,api_visibility="private")
        inspect.click(lambda k:show(m.read(k)),job,[status,product],api_visibility="private")
        resume.click(lambda k,ok:show(m.resume(k,ok)),[job,confirm],[status,product],
                     concurrency_id="creative",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        approve.click(lambda k:show(m.validate(k)),job,[status,product],
                     concurrency_id="creative",concurrency_limit=1,api_visibility="private")
