"""Mission créative IA depuis un brief, sans service commercial."""
import missions_creatives as m
import planificateur_ia as p
import transcription as t
import file_missions as queue
import direction_africaine as da


def installer(gr):
    with gr.Tab("Réalisation autonome",id="creative"):
        gr.HTML('<div class="studio-step"><h3>1 · Imaginer votre clip</h3><p>Décrivez la création ou partez d’un modèle artistique.</p></div>')
        gr.Markdown("Ollama local + génération d'images + musique ACE Music ou ComfyUI + animation facultative. "
                    "Les profils et modèles doivent être installés et vérifiés. La conversion vers votre timbre est optionnelle et requiert Seed-VC, Demucs et votre référence locale. "
                    "Les contrôles actuels sont techniques, pas artistiques. Le mode sans profil vidéo produit un clip illustré.")
        brief=gr.Textbox(label="Votre mission",lines=5,max_length=5000)
        with gr.Accordion("Direction artistique Afrique et Côte d’Ivoire",open=True):
            template=gr.Dropdown(da.choices("templates"),value="excellence",label="Modèle de clip")
            character=gr.Dropdown(da.choices("characters"),value="chorale",label="Personnage ou groupe")
            outfit=gr.Dropdown(da.choices("outfits"),value="scolaire-f",label="Tenue")
            details=gr.Textbox(label="Précisions créatives",max_length=2200,lines=2)
            build=gr.Button("Préparer la mission artistique")
            def select_template(k):
                a,b=da.default_selection(k)
                return gr.update(value=a),gr.update(value=b)
            def compose(k,a,b,extra):
                try:return da.compose(k,a,b,extra)
                except ValueError as exc:raise gr.Error(str(exc)) from None
            template.change(select_template,template,[character,outfit],api_visibility="private")
            build.click(compose,[template,character,outfit,details],brief,api_visibility="private")
        with gr.Accordion("Catalogue prévisionnel des voix africaines",open=False):
            gr.Markdown("100 cibles de recrutement et qualification, pas 100 voix disponibles. Les références et consentements doivent être obtenus séparément.")
            gr.JSON(value=da.voice_targets,label="Cibles de qualification")
        gr.HTML('<div class="studio-step"><h3>2 · Préparer la production</h3><p>Choisissez des moteurs déjà installés et la durée.</p></div>')
        model=gr.Dropdown([],label="Scénariste Ollama local")
        image=gr.Dropdown(["SD-Turbo local","Pool GPU privé",*m.profile_choices("image")],value="SD-Turbo local",label="Moteur image")
        music=gr.Dropdown(m.music_choices(),label="Moteur musical local")
        video=gr.Dropdown([("Clip illustré",""),*[(x,x) for x in m.profile_choices("animation")]],value="",label="Animation image→vidéo")
        refresh=gr.Button("Détecter les moteurs installés")
        with gr.Row():
            strategy=gr.Radio(list(m.STRATEGIES),value="Équilibre",label="Stratégie")
            duration=gr.Slider(5,120,value=20,step=1,label="Durée finale (s)")
            chant=gr.Checkbox(value=True,label="Chanson avec paroles")
        personal=gr.Checkbox(value=False,label="Utiliser ma voix préférentielle pour le chant (Seed-VC local)")
        asr=gr.Dropdown([("Non activé",""),*[(x,x) for x in t.installed()]],value="",label="Contrôle des paroles par transcription locale (indicatif)")
        with gr.Accordion("Conseil de qualification et corrections",open=False):
            critic=gr.Dropdown([("Désactivé","")],value="",label="Modèle local de critique visuelle (compatible vision)")
            repair=gr.Checkbox(value=False,label="Autoriser au plus deux nouvelles animations ciblées ; aucune approbation automatique.")
            gr.Markdown("Le contrôle repose sur cinq images par plan. Les corrections sont indicatives, sans preuve de synchronisation labiale ou corporelle. Le mode est facultatif et exige un moteur vidéo local.")
        compare=gr.Button("Comparer les stratégies et délais mesurés")
        with gr.Accordion("Détails des estimations",open=False):
            estimates=gr.JSON(label="Estimations (si calibrées)")
        consent=gr.Checkbox(value=False,label="J'autorise les moteurs de confiance, et l'envoi des descriptions aux GPU privés si ce mode est choisi. Aucun service payant. Je dispose des droits sur la production.")
        launch=gr.Button("Lancer la mission",variant="primary")
        gr.HTML('<div class="studio-step"><h3>3 · Suivre, visionner et valider</h3><p>Consultez le résultat et les contrôles avant votre décision finale.</p></div>')
        job=gr.Dropdown(m.list_missions(),label="Missions enregistrées")
        reload=gr.Button("Actualiser les missions")
        inspect=gr.Button("Consulter")
        confirm=gr.Checkbox(value=False,label="Aucune autre exécution de cette mission n'est active")
        resume=gr.Button("Reprendre")
        approve=gr.Button("Valider le résultat")
        headline=gr.Markdown("Aucune mission sélectionnée.")
        product=gr.Video(label="Clip à valider",interactive=False)
        with gr.Accordion("Journal détaillé et contrôles",open=False):
            status=gr.JSON(label="Journal et contrôles (Consulter pour actualiser)")
        def detect():
            try:
                names=p.models()
            except (ValueError,OSError,KeyError,TypeError):
                names=[]
            return (gr.update(choices=names),gr.update(choices=["SD-Turbo local","Pool GPU privé",*m.profile_choices("image")]),
                    gr.update(choices=m.music_choices()),gr.update(choices=[("Clip illustré",""),*[(x,x) for x in m.profile_choices("animation")]]),gr.update(choices=[("Non activé",""),*[(x,x) for x in t.installed()]]),gr.update(choices=[("Désactivé",""),*[(x,x) for x in names]]))
        def show(r):
            states={"prepare":"Mission préparée","en_cours":"Production en cours","attente":"Calcul en attente","a_valider":"Clip à visionner et valider","valide":"Production validée","echec":"Production interrompue"}
            return states.get(r.get("state"),r.get("state","État non confirmé")),r,r.get("output")
        def run(*args):
            try:
                key=m.create(*args)
                queue.enqueue("creative",key)
                queue.start()
                r=m.read(key)
                return gr.update(choices=m.list_missions(),value=key),*show(r)
            except (ValueError,OSError,KeyError,TypeError) as exc:
                raise gr.Error(str(exc)) from None
        refresh.click(detect,outputs=[model,image,music,video,asr,critic],api_visibility="private")
        compare.click(lambda d,i,a,v,l,s,pv,w,cm,ar:{q:m.estimate(q,d,i,a,v,l,s,pv,w,cm,ar) for q in m.STRATEGIES},
                      [duration,image,music,video,model,chant,personal,asr,critic,repair],estimates,api_visibility="private")
        launch.click(run,[brief,model,strategy,duration,chant,image,music,video,consent,personal,asr,critic,repair],
                     [job,headline,status,product],concurrency_id="creative",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        reload.click(lambda:gr.update(choices=m.list_missions()),outputs=job,api_visibility="private")
        inspect.click(lambda k:show(m.read(k)),job,[headline,status,product],api_visibility="private")
        def manual_resume(k,ok):
            queue.assert_manual("creative",k)
            return show(m.resume(k,ok))
        resume.click(manual_resume,[job,confirm],[status,product],
                     concurrency_id="creative",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        approve.click(lambda k:show(m.validate(k)),job,[status,product],
                     concurrency_id="creative",concurrency_limit=1,api_visibility="private")
