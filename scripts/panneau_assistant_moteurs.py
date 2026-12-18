import assistant_moteurs as a
import planificateur_ia as planner
import casting_heritage as casting

def installer(gr):
    with gr.Tab("Installation et qualification",id="assistant-moteurs"):
        gr.HTML('<div class="studio-step"><h3>1 · Vérifier votre ordinateur</h3><p>Diagnostic local sans téléchargement ni génération. Aucun service payant automatique.</p></div>')
        net=gr.Checkbox(value=False,label="Autoriser la vérification des services locaux (boucle locale seulement).")
        run=gr.Button("Analyser cet ordinateur",variant="primary")
        summary=gr.Markdown("Lancez le diagnostic pour connaître les composants disponibles.")
        table=gr.Dataframe(headers=["Composant","État","Action proposée"],datatype=["str","str","str"],interactive=False,wrap=True)
        with gr.Accordion("Détails techniques et rapport",open=False):
            report=gr.JSON(label="Diagnostic et instructions")
            file=gr.File(label="Rapport JSON",interactive=False)
        def diagnostic(ok):
            r,path=a.report(ok)
            names={"prerequis_detectes":"Prérequis détectés — essai requis","incomplet":"À compléter","non_confirme":"Non confirmé"}
            rows=[[x["moteur"],names.get(x["etat"],x["etat"]),x["installation"]] for x in r["moteurs"]]
            n=sum(x["etat"]=="prerequis_detectes" for x in r["moteurs"])
            msg=f"**{n}/{len(rows)} moteurs avec prérequis détectés** · {r['disque_libre_gio']} Gio libres. Aucun moteur homologué par ce seul diagnostic."
            if r["alertes"]:msg+="\n\n"+ "\n".join("- "+x for x in r["alertes"])
            return msg,rows,r,path
        run.click(diagnostic,net,[summary,table,report,file],api_visibility="private",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>2 · Produire un échantillon réel</h3><p>Choisissez un moteur déjà installé. Les références vocales restent locales.</p></div>')
        kind=gr.Radio([("Montage FFmpeg","ffmpeg"),("Scénario Ollama","ollama"),("Image SD-Turbo","sd"),("Voix Chatterbox","chatterbox"),("Voix synthétique Piper","piper"),("Transcription Tiny sur voix synthétique","whisper"),("Séparation HTDemucs","demucs"),("Conversion Seed-VC sur voix synthétique","seed")],value="ffmpeg",label="Essai")
        model=gr.Dropdown([],label="Modèle Ollama local")
        voice=gr.Dropdown(casting.choices(),label="Voix autorisée")
        def refresh():
            try:models=planner.models()
            except Exception:models=[]
            return gr.update(choices=models),gr.update(choices=casting.choices())
        gr.Button("Actualiser les modèles et voix locales").click(refresh,outputs=[model,voice],api_visibility="private")
        consent=gr.Checkbox(value=False,label="J'autorise l'essai local choisi, y compris l'utilisation de la voix sélectionnée.")
        test=gr.Button("Produire un échantillon réel",variant="primary")
        verdict=gr.Markdown("Aucun essai effectué.")
        output=gr.File(label="Échantillon produit",interactive=False)
        video=gr.Video(label="Visionner l’essai",interactive=False,visible=False)
        image=gr.Image(label="Examiner l’image",interactive=False,visible=False)
        audio=gr.Audio(label="Écouter la voix",interactive=False,visible=False)
        with gr.Accordion("Rapport technique",open=False):
            result=gr.JSON(label="Résultat de qualification")
            evidence=gr.File(label="Rapport de qualification",interactive=False)
        def smoke(k,m,v,ok):
            r,p,e=a.smoke(k,"tiny" if k=="whisper" else m,v,ok)
            msg="**Échantillon produit — à examiner.**" if p else "**Essai non confirmé.** Consultez le rapport technique."
            return msg,p,gr.update(value=p if k=="ffmpeg" else None,visible=bool(p and k=="ffmpeg")),gr.update(value=p if k=="sd" else None,visible=bool(p and k=="sd")),gr.update(value=p if k in ("chatterbox","piper","demucs","seed") else None,visible=bool(p and k in ("chatterbox","piper","demucs","seed"))),r,e
        test.click(smoke,[kind,model,voice,consent],[verdict,output,video,image,audio,result,evidence],api_visibility="private",concurrency_limit=1,trigger_mode="once")
        import qualification_externe as ext
        with gr.Accordion("3 · Qualifier les moteurs asynchrones locaux",open=False):
            gr.Markdown("Sélectionnez uniquement un profil local approuvé. Aucune API payante, aucun média personnel. La soumission est effectuée une seule fois ; la collecte ne relance pas.")
            engine=gr.Radio([("ACE Music","ace"),("ACE-Step","ace_step"),("Wan-Dancer","wan"),("InfiniteTalk","infinite")],value="ace",label="Moteur")
            profile=gr.Dropdown([],label="Profil local dédié")
            refresh_profiles=gr.Button("Actualiser les profils")
            refresh_profiles.click(lambda k:gr.update(choices=ext.profiles(k),value=None),engine,profile,api_visibility="private")
            engine.change(lambda k:gr.update(choices=ext.profiles(k),value=None),engine,profile,api_visibility="private")
            agree=gr.Checkbox(False,label="J'autorise un essai unique sur le moteur local configuré.")
            job=gr.Dropdown(ext.jobs(),label="Tâche de qualification")
            state=gr.JSON(label="État de la qualification")
            report2=gr.File(label="Rapport",interactive=False)
            media=gr.File(label="Production à examiner",interactive=False)
            def launch(k,p,ok):
                r,path=ext.launch(k,p,ok)
                return gr.update(choices=ext.jobs(),value=r["id"]),r,path
            def collect(k,ok):
                r,f,path=ext.collect(k,ok)
                return r,path,f
            gr.Button("Soumettre une fois",variant="primary").click(launch,[engine,profile,agree],[job,state,report2],api_visibility="private",concurrency_limit=1,trigger_mode="once")
            gr.Button("Actualiser les tâches").click(lambda:gr.update(choices=ext.jobs()),outputs=job,api_visibility="private")
            gr.Button("Collecter la sortie sans relancer").click(collect,[job,agree],[state,report2,media],api_visibility="private",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>4 · Consolider la recette</h3><p>Dans Recette générale, associez le rapport et l’échantillon. Une preuve cohérente ne vaut pas homologation artistique.</p></div>')
