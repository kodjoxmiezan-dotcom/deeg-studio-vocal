import capsule_pedagogique as cap
import scenarisation_pedagogique as s
import exercices_pedagogiques as ex
import planificateur_ia as planner

def installer(gr):
    with gr.Tab("Capsules et exercices",id="capsule-pedagogique"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Voir, comprendre, s’exercer.</h2><p>Monter une phase de classe et préparer des activités validées.</p></div>')
        project=gr.Dropdown([],label="Projet pédagogique validé")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=[(r["title"],r["project"]) for r in s.model_library()]),outputs=project,api_visibility="private")
        storyboard=gr.Textbox(label="Référence du storyboard validé (depuis Scénarisation de classe)")
        phase=gr.Number(value=1,minimum=1,maximum=8,precision=0,label="Phase")
        consent=gr.Checkbox(value=False,label="Autoriser le traitement local de ces ressources.")
        gr.HTML('<div class="studio-step"><h3>1 · Tableau pédagogique</h3><p>Texte exact de la fiche, apparition progressive des lignes, sans génération de texte par une IA visuelle.</p></div>')
        board=gr.Video(label="Prévisualiser le tableau animé",interactive=False)
        gr.Button("Produire le tableau").click(cap.preview_board,[project,storyboard,phase,consent],board,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>2 · Monter la phase de classe</h3><p>Répliques d’un lot cinéma validé, pauses et activités du storyboard. Pas de substitution silencieuse.</p></div>')
        job=gr.Textbox(label="Identifiant du lot cinéma validé")
        clips=gr.File(label="Plans d’activité filmés (ordre du storyboard)",file_count="multiple",type="filepath",file_types=[".mp4",".mov",".mkv",".webm"])
        illustrated=gr.Checkbox(value=False,label="Choisir explicitement des tableaux illustrés pour les activités non filmées.")
        ambience=gr.File(label="Ambiance de classe autorisée (facultative, plans filmés uniquement)",type="filepath",file_types=[".wav",".mp3",".flac",".m4a"])
        gain=gr.Slider(-40,-20,value=-30,step=1,label="Atténuation de l’ambiance (dB)")
        video=gr.Video(label="Phase montée — à valider",interactive=False)
        captions=gr.File(label="Sous-titres exacts",interactive=False)
        with gr.Accordion("Rapport de montage",open=False):
            report=gr.JSON()
            evidence=gr.File(label="Rapport JSON",interactive=False)
        gr.Button("Assembler la phase",variant="primary").click(cap.assemble,[project,storyboard,phase,job,clips,illustrated,consent,ambience,gain],[video,captions,report,evidence],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>3 · Préparer les exercices interactifs</h3><p>QCM et vrai/faux, corrigés et feedbacks vérifiables. Validation pédagogique avant utilisation.</p></div>')
        model=gr.Dropdown([],label="Modèle IA local")
        def models():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Détecter les modèles locaux").click(models,outputs=model,api_visibility="private")
        count=gr.Slider(2,12,value=4,step=1,label="Nombre d’exercices")
        raw=gr.Code(language="json",label="Questions, options et corrigés à examiner",lines=12)
        bank=gr.Textbox(label="Identifiant de la banque validée",interactive=False)
        approve=gr.Checkbox(value=False,label="J'ai vérifié la justesse des réponses et la qualité des feedbacks.")
        def generate(k,m,n):return ex.generate(k,m,n),False,""
        gr.Button("Proposer des exercices").click(generate,[project,model,count],[raw,approve,bank],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Button("Valider la banque").click(ex.approve,[project,raw,approve],bank,api_visibility="private")
        gr.HTML('<div class="studio-step"><h3>4 · Tester le parcours apprenant</h3><p>Une réponse à la fois, correction expliquée, progression et bilan.</p></div>')
        state=gr.State(None)
        question=gr.Textbox(label="Question",interactive=False)
        options=gr.Radio([],label="Choisissez une réponse")
        feedback=gr.Textbox(label="Correction et feedback",interactive=False,lines=5)
        progress=gr.Markdown("Aucune activité lancée.")
        submit=gr.Button("Valider ma réponse",variant="primary",interactive=False)
        next_button=gr.Button("Exercice suivant",interactive=False)
        def start(k,b):
            st=ex.start(k,b);q,o=ex.question(st)
            return st,q,gr.update(choices=o,value=None,interactive=True),"","Question 1",gr.update(interactive=True),gr.update(interactive=False)
        gr.Button("Commencer l'activité").click(start,[project,bank],[state,question,options,feedback,progress,submit,next_button],api_visibility="private")
        def respond(st,choice):
            if st is None:raise gr.Error("Lancez une activité.")
            st,result=ex.answer(st,choice);n=len(st["order"]);pos=st["position"]
            msg=("Réponse correcte." if result["correct"] else "Réponse à revoir.")+"\n"+result["feedback"]+"\nRéponse attendue : "+result["reponse_attendue"]+"\nCours : "+result["extrait_cours"]
            return st,gr.update(interactive=False),msg,f"**{pos}/{n} réponses · {st['score']} correcte(s).**",gr.update(interactive=False),gr.update(interactive=pos<n)
        submit.click(respond,[state,options],[state,options,feedback,progress,submit,next_button],api_visibility="private",concurrency_limit=1,trigger_mode="once")
        def advance(st):
            q,o=ex.question(st)
            return q,gr.update(choices=o,value=None,interactive=True),"",gr.update(interactive=True),gr.update(interactive=False)
        next_button.click(advance,state,[question,options,feedback,submit,next_button],api_visibility="private")
        project.change(lambda:(None,"","",gr.update(choices=[],value=None), "", "Aucune activité lancée.",gr.update(interactive=False),gr.update(interactive=False)),outputs=[state,bank,question,options,feedback,progress,submit,next_button],api_visibility="private")
