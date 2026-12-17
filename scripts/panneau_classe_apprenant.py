import bibliotheque_classes as rooms
import personnages_prives as persons
import scenarisation_pedagogique as s
import parcours_apprenant as learn
import exercices_pedagogiques as ex
import planificateur_ia as planner

def installer(gr):
    with gr.Tab("Décors et distribution",id="decors-classe"):
        gr.Markdown("### Bibliothèque de classes ivoiriennes\nEnregistrez vos vues autorisées, de préférence sans personnes identifiables. Les angles ne sont pas générés automatiquement.")
        name=gr.Textbox(label="Nom de la salle")
        desc=gr.Textbox(label="Description : mobilier, tableau, lumière, niveau")
        files=[];angles=[]
        for angle in rooms.ANGLES:
            files.append(gr.Image(type="filepath",label=angle+" (facultatif)"))
            angles.append(angle)
        ok=gr.Checkbox(value=False,label="Je dispose des droits sur ces images et autorise leur conservation locale.")
        room=gr.Dropdown(rooms.choices(),label="Salle enregistrée")
        gallery=gr.Gallery(label="Vues de référence",columns=2)
        def save(n,d,o,*images):
            chosen=[(a,i) for a,i in zip(angles,images) if i]
            k=rooms.register(n,d,[i for a,i in chosen],[a for a,i in chosen],o)
            return gr.update(choices=rooms.choices(),value=k),rooms.room_preview(k),False
        gr.Button("Enregistrer la salle",variant="primary").click(save,[name,desc,ok,*files],[room,gallery,ok],api_visibility="private")
        room.change(rooms.room_preview,room,gallery,api_visibility="private")
        gr.Button("Actualiser les salles").click(lambda:gr.update(choices=rooms.choices()),outputs=room,api_visibility="private")
        project=gr.Dropdown([],label="Projet pédagogique")
        import studio_pedagogique as p
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=p.projects()),outputs=project,api_visibility="private")
        result=gr.JSON(label="Références copiées ou plan de distribution")
        attach_ok=gr.Checkbox(value=False,label="Autoriser la copie des références dans le projet.")
        def attach(k,r,ok):
            if not ok:raise gr.Error("Autorisez la copie locale.")
            return rooms.add_to_project(k,r)
        gr.Button("Associer au nouveau projet (avant la fiche)").click(attach,[project,room,attach_ok],result,api_visibility="private")
        gr.Markdown("### Distribution secondaire\nRéutilisez les variantes validées dans Personnages et danse. Les décors et portraits sont des références, pas un rendu collectif.")
        storyboard=gr.Textbox(label="Référence du storyboard validé")
        chars=[];outfits=[]
        for role in ("Enseignant(e)","Élève A","Élève B"):
            with gr.Row():
                ch=gr.Dropdown([],label=role+" — personnage")
                outfit=gr.Dropdown([],label=role+" — tenue")
                ch.change(lambda k:gr.update(choices=persons.variants(k),value=None),ch,outfit,api_visibility="private")
                chars.append(ch);outfits.append(outfit)
        gr.Button("Actualiser les personnages").click(lambda:tuple(gr.update(choices=persons.choices()) for _ in chars),outputs=chars,api_visibility="private")
        rights=gr.Checkbox(value=False,label="Confirmer les références fictives ou autorisées et la cohérence vestimentaire.")
        def plan(k,b,r,o,*args):
            return rooms.cast_plan(k,b,r,list(args[:3]),list(args[3:]),o)
        gr.Button("Préparer la distribution").click(plan,[project,storyboard,room,rights,*chars,*outfits],result,api_visibility="private")
    with gr.Tab("Espace apprenant",id="espace-apprenant"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Ma leçon interactive.</h2><p>Visionner, comprendre, s’exercer, puis demander une remédiation.</p></div>')
        project=gr.Dropdown([],label="Leçon")
        gr.Button("Actualiser les leçons").click(lambda:gr.update(choices=[(x["title"],x["project"]) for x in s.model_library()]),outputs=project,api_visibility="private")
        release=gr.Dropdown([],label="Version pédagogique approuvée")
        with gr.Accordion("Préparation par l'enseignant",open=False):
            story=gr.Textbox(label="Storyboard validé")
            bank=gr.Textbox(label="Banque d’exercices validée")
            films=gr.File(file_count="multiple",type="filepath",file_types=[".mp4"],label="Vidéos des phases, dans l’ordre")
            reports=gr.File(file_count="multiple",type="filepath",file_types=[".json"],label="Rapports de montage correspondants, dans le même ordre")
            approve=gr.Checkbox(value=False,label="J’ai visionné toutes les phases et vérifié leur conformité pédagogique et audiovisuelle.")
            def publish(k,st,b,f,r,ok):
                x=learn.publish(k,st,b,f,r,ok)
                return gr.update(choices=learn.choices(k),value=x["id"]),False
            gr.Button("Approuver le parcours local").click(publish,[project,story,bank,films,reports,approve],[release,approve],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        phase=gr.Dropdown([],label="Phase de la leçon")
        video=gr.Video(label="Capsule pédagogique",interactive=False)
        note=gr.Textbox(label="Nature des plans",interactive=False)
        state=gr.State(None)
        question=gr.Textbox(label="Question",interactive=False)
        options=gr.Radio([],label="Choisis ta réponse")
        feedback=gr.Textbox(label="Feedback",lines=4,interactive=False)
        progress=gr.Markdown("Aucun exercice commencé.")
        submit=gr.Button("Valider",interactive=False)
        nxt=gr.Button("Suivant",interactive=False)
        def reset(k):
            return gr.update(choices=learn.choices(k),value=None),gr.update(choices=[],value=None),None,None,"","",gr.update(choices=[],value=None),"","Aucun exercice commencé.",gr.update(interactive=False),gr.update(interactive=False)
        project.change(reset,project,[release,phase,video,state,note,question,options,feedback,progress,submit,nxt],api_visibility="private")
        def phases(k,r):
            if not r:return gr.update(choices=[],value=None),None,"",None,"",gr.update(choices=[],value=None),"","Aucun exercice commencé.",gr.update(interactive=False),gr.update(interactive=False)
            x=learn.load(k,r)
            return gr.update(choices=[(f"{v['phase']} · {v['title']}",v["phase"]) for v in x["phases"]],value=None),None,"",None,"",gr.update(choices=[],value=None),"","Aucun exercice commencé.",gr.update(interactive=False),gr.update(interactive=False)
        release.change(phases,[project,release],[phase,video,note,state,question,options,feedback,progress,submit,nxt],api_visibility="private")
        def show(k,r,n):
            if n is None:return None,""
            path,msg,title=learn.video(k,r,n)
            return path,msg
        phase.change(show,[project,release,phase],[video,note],api_visibility="private")
        def start(k,r):
            st=learn.start(k,r);q,o=ex.question(st)
            return st,q,gr.update(choices=o,value=None,interactive=True),"","Question 1",gr.update(interactive=True),gr.update(interactive=False)
        gr.Button("Je vérifie mes acquis").click(start,[project,release],[state,question,options,feedback,progress,submit,nxt],api_visibility="private")
        def respond(st,v):
            if st is None:raise gr.Error("Commence l'activité.")
            st,res=ex.answer(st,v);pos=st["position"];n=len(st["order"])
            return st,gr.update(interactive=False),("Bravo, tu as trouvé la bonne réponse." if res["correct"] else "Revois ta réponse.")+"\n"+res["feedback"]+"\nRéponse attendue : "+res["reponse_attendue"]+"\n"+res["extrait_cours"],f"{st['score']} correcte(s) · {pos}/{n}",gr.update(interactive=False),gr.update(interactive=pos<n)
        submit.click(respond,[state,options],[state,options,feedback,progress,submit,nxt],api_visibility="private",trigger_mode="once",concurrency_limit=1)
        def advance(st):
            q,o=ex.question(st)
            return q,gr.update(choices=o,value=None,interactive=True),"",gr.update(interactive=True),gr.update(interactive=False)
        nxt.click(advance,state,[question,options,feedback,submit,nxt],api_visibility="private")
        gr.Markdown("### Mon tuteur local\nPose une question sur la leçon ou propose ta réponse à l’exercice. Les feedbacks IA sont indicatifs.")
        model=gr.Dropdown([],label="Modèle local")
        def models():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Actualiser les modèles").click(models,outputs=model,api_visibility="private")
        ask=gr.Textbox(label="Ma question")
        explain=gr.Textbox(label="Explication",interactive=False,lines=4)
        hint=gr.Textbox(label="Indice",interactive=False)
        exercise=gr.Textbox(label="Nouvel exercice",interactive=False)
        citation=gr.Textbox(label="Extrait du cours",interactive=False)
        answer=gr.Textbox(label="Ma réponse libre")
        def tutor(k,r,m,q,a="",prev=""):
            x=learn.tutor(k,r,m,q,a,prev)
            return x["explication"],x["indice"],x["exercice"],x["extrait_cours"],""
        gr.Button("Demander une explication").click(tutor,[project,release,model,ask],[explain,hint,exercise,citation,answer],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Button("Corriger ma réponse et me proposer un exercice").click(tutor,[project,release,model,ask,answer,exercise],[explain,hint,exercise,citation,answer],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        release.change(lambda:("","","","","",""),outputs=[ask,explain,hint,exercise,citation,answer],api_visibility="private")
