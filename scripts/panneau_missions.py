"""Interface du directeur de missions et du profil vocal."""
import directeur_missions as d
import voix_privee as v
import styles_voix as styles
import qualification_voix as qual
import transcription as asr


def installer(gr):
    with gr.Tab("Missions IA",id="missions"):
        gr.Markdown("### Confiez une mission au studio\nPilote autonome : clips illustrés à partir de vos images et d'un morceau fourni ou d'un instrumental classique. Les missions chantées et films multi-personnages sont planifiables mais bloquées avant exécution tant que les moteurs manquent.")
        brief=gr.Textbox(label="Mission",lines=4,max_length=5000)
        mode=gr.Radio(list(d.MODES),value=d.MODES[0],label="Production")
        quality=gr.Radio(list(d.QUALITY),value="Équilibrée",label="Priorité")
        duration=gr.Slider(1,300,value=30,step=1,label="Durée du produit (secondes)")
        images=gr.File(label="Images des plans",file_count="multiple",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        audio=gr.Audio(label="Musique fournie (mode correspondant)",type="filepath")
        consent=gr.Checkbox(value=False,label="J'autorise la production locale gratuite et confirme mes droits sur les médias.")
        compare=gr.Button("Comparer les options et délais")
        plans=gr.JSON(label="Plans et estimations")
        launch=gr.Button("Confier la mission aux agents",variant="primary")
        mission=gr.Dropdown(d.list_missions(),label="Missions enregistrées")
        refresh=gr.Button("Actualiser les missions")
        inspect=gr.Button("Consulter la mission")
        recover=gr.Checkbox(value=False,label="J'ai vérifié qu'aucune exécution n'est encore active.")
        resume=gr.Button("Reprendre une mission interrompue")
        approve=gr.Button("Valider le produit final")
        report=gr.JSON(label="Journal et qualification")
        output=gr.Video(label="Produit à valider",interactive=False)
        def show(rec):
            return rec,rec.get("output")
        def run(*args):
            try:
                key=d.create(*args)
                rec=d.execute(key)
                return gr.update(choices=d.list_missions(),value=key),*show(rec)
            except (OSError,ValueError,TypeError,KeyError) as exc:
                raise gr.Error(str(exc)) from None
        compare.click(lambda m,l,i:{q:d.plan(m,q,l,len(i or [])) for q in d.QUALITY},
                      [mode,duration,images],plans,api_visibility="private")
        launch.click(run,[brief,mode,quality,duration,images,audio,consent],
                     [mission,report,output],concurrency_id="missions",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        refresh.click(lambda:gr.update(choices=d.list_missions()),outputs=mission,api_visibility="private")
        inspect.click(lambda k:show(d.read(k)),mission,[report,output],api_visibility="private")
        resume.click(lambda k,ok:show(d.resume(k,ok)),[mission,recover],[report,output],
                     concurrency_id="missions",concurrency_limit=1,trigger_mode="once",api_visibility="private")
        approve.click(lambda k:show(d.validate(k)),mission,[report,output],
                     concurrency_id="missions",concurrency_limit=1,api_visibility="private")
    with gr.Tab("Ma voix",id="voice-profile"):
        gr.Markdown("### Votre voix préférentielle\nEnregistrez 20 à 30 secondes en parlant naturellement, sans musique. Dix secondes sont conservées localement pour le conditionnement Chatterbox. Aucune transmission réseau par cet atelier.")
        pack=gr.File(label="Pack privé des deux styles (ZIP)",file_types=[".zip"],type="filepath")
        pack_ok=gr.Checkbox(value=False,label="Ce sont mes propres enregistrements ; j’autorise la synthèse locale.")
        import_pack=gr.Button("Importer mes deux styles",variant="primary")
        catalog=gr.JSON(value=styles.available,label="Styles personnels disponibles")
        source=gr.Audio(sources=["microphone","upload"],type="filepath",label="Votre référence")
        ok=gr.Checkbox(value=False,label="C'est ma voix ; j'autorise son utilisation locale pour mes productions.")
        enroll=gr.Button("Enregistrer une référence de secours",variant="primary")
        remove=gr.Button("Retirer mes références vocales")
        remove_ok=gr.Checkbox(value=False,label="Confirmer le retrait des références enregistrées.")
        message=gr.Textbox(label="État",interactive=False)
        gr.Markdown("### Qualification des deux styles\nCinq essais : texte identique dans les deux styles, narration, jeu et dialogue. Les mesures acoustiques ne prouvent pas la ressemblance du timbre.")
        test_ok=gr.Checkbox(value=False,label="J’autorise les cinq synthèses locales avec ma voix.")
        model=gr.Dropdown([("Sans transcription",""),*[(x,x) for x in asr.installed()]],value="",label="Contrôle lexical facultatif")
        test=gr.Button("Lancer les essais de qualification")
        results=gr.JSON(label="Rapport des agents")
        samples=gr.File(label="Cinq essais audio",file_count="multiple",interactive=False)
        report=gr.File(label="Rapport JSON",interactive=False)
        mission_text=gr.Textbox(label="Mission vocale à réaliser",lines=3)
        speech=gr.Textbox(label="Texte à prononcer",lines=3,max_length=500)
        style_choice=gr.Radio([("Automatique","auto"),("Calme","calme"),("Animateur","animation")],value="auto",label="Style")
        speak_ok=gr.Checkbox(value=False,label="J’autorise cette synthèse locale.")
        speak=gr.Button("Confier la narration à l’agent vocal")
        output_voice=gr.Audio(label="Narration générée",interactive=False)
        output_style=gr.Textbox(label="Style retenu",interactive=False)
        def run_tests(ok,model):
            try:
                return qual.qualify(ok,model or None)
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        def run_speech(brief,text,style,ok):
            try:
                key=qual.key_for(brief or text,style)
                return qual.cast.speak(key,text,ok),qual.choose(brief or text,style)
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        test.click(run_tests,[test_ok,model],[results,samples,report],api_visibility="private",concurrency_id="voice-profile",concurrency_limit=1,trigger_mode="once")
        speak.click(run_speech,[mission_text,speech,style_choice,speak_ok],[output_voice,output_style],api_visibility="private",concurrency_id="voice-profile",concurrency_limit=1,trigger_mode="once")
        def add(path,consent):
            try:
                return v.enroll(path,consent)
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        def add_pack(path,consent):
            try:
                return styles.import_pack(path,consent),styles.available(),False
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        import_pack.click(add_pack,[pack,pack_ok],[message,catalog,pack_ok],api_visibility="private",concurrency_id="voice-profile",concurrency_limit=1)
        enroll.click(add,[source,ok],message,api_visibility="private",concurrency_id="voice-profile",concurrency_limit=1)
        remove.click(lambda ok:(v.revoke() if ok else "Confirmez le retrait.",styles.available()),remove_ok,[message,catalog],
                     api_visibility="private",concurrency_id="voice-profile",concurrency_limit=1)
