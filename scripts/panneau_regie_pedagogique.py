import regie_pedagogique as reg
import directeur_pedagogique as dr
import studio_pedagogique as p
import casting_heritage as cast
import cinema_agents as cinema
import activites_classe as act
import qualification_pedagogique as qual

def installer(gr):
    with gr.Tab("Régie pédagogique",id="regie-pedagogique"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>De la préproduction à la leçon.</h2><p>Rattachez les plans approuvés, montez les phases et validez la leçon sans refaire les étapes réussies.</p></div>')
        project=gr.Dropdown(p.projects(),label="Projet")
        mission=gr.Dropdown([],label="Mission de préproduction validée")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=p.projects()),outputs=project,api_visibility="private")
        def missions(k):
            if not k:return gr.update(choices=[],value=None)
            return gr.update(choices=[(name,j) for name,j in dr.choices(k) if dr.read(k,j)["state"]=="preproduction_validee"],value=None)
        project.change(missions,project,mission,api_visibility="private")
        gr.Button("Actualiser les missions").click(missions,project,mission,api_visibility="private")
        overview=gr.Dataframe(headers=["Phase","Cinéma","Activités rattachées","Montage","Avis"],interactive=False,wrap=True)
        with gr.Accordion("Distribution commune (à fixer une seule fois)",open=False):
            voices=[];portraits=[]
            for role in ("Enseignant(e)","Élève A","Élève B"):
                with gr.Row():
                    voices.append(gr.Dropdown([],label=role+" — voix adulte autorisée"))
                    portraits.append(gr.Image(type="filepath",label=role+" — portrait autorisé ou fictif"))
            profile=gr.Dropdown([],label="Profil cinéma local")
            def engines():return (*[gr.update(choices=cast.choices()) for _ in voices],gr.update(choices=cinema.profiles()))
            gr.Button("Actualiser les voix et profils").click(engines,outputs=[*voices,profile],api_visibility="private")
            rights=gr.Checkbox(value=False,label="J’autorise ces références locales et confirme les droits.")
            def init(k,j,*args):
                reg.initialize(k,j,list(args[:3]),list(args[3:6]),args[6],args[7])
                return reg.status(k,j),False
            gr.Button("Fixer la distribution").click(init,[project,mission,*voices,*portraits,profile,rights],[overview,rights],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Markdown("### 1 · Préparer et rattacher les plans\nLe calcul neuronal et le visionnage des plans restent dans Cinéma animé et Plans collectifs. Aucun calcul lourd n'est lancé par la régie.")
        phase=gr.Number(value=1,minimum=1,maximum=8,precision=0,label="Phase")
        consent=gr.Checkbox(value=False,label="Autoriser la préparation, le rattachement ou le montage local.")
        job=gr.Textbox(label="Identifiant du lot cinéma")
        def prepare(k,j,n,ok):
            lot=reg.prepare_cinema(k,j,n,ok);return lot,reg.status(k,j)
        gr.Button("Préparer le lot cinéma de cette phase").click(prepare,[project,mission,phase,consent],[job,overview],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        def attach(k,j,n,lot,ok):
            reg.attach_cinema(k,j,n,lot,ok);return reg.status(k,j)
        gr.Button("Rattacher un lot existant ou le remplacer").click(attach,[project,mission,phase,job,consent],overview,api_visibility="private")
        activity=gr.Textbox(label="Identifiant du plan collectif approuvé")
        def attach_a(k,j,a,ok):
            reg.attach_activity(k,j,a,ok);return reg.status(k,j),""
        gr.Button("Rattacher ou remplacer ce plan").click(attach_a,[project,mission,activity,consent],[overview,activity],api_visibility="private")
        gr.Button("Actualiser l'état de production").click(reg.status,[project,mission],overview,api_visibility="private")
        gr.Markdown("### 2 · Monter et examiner une phase\nLes plans manquants bloquent le montage. Les corrections ciblées archivent le montage précédent de la phase concernée.")
        video=gr.Video(label="Phase montée",interactive=False)
        subtitles=gr.File(label="Sous-titres",interactive=False)
        report=gr.File(label="Rapport de montage",interactive=False)
        def mount(k,j,n,ok):
            m=reg.assemble(k,j,n,ok);return m["video"],m["srt"],m["report"],reg.status(k,j)
        gr.Button("Monter ou retrouver la phase",variant="primary").click(mount,[project,mission,phase,consent],[video,subtitles,report,overview],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        checks=[gr.Radio(list(qual.STATES),label=label,value=None) for label in qual.CRITERIA]
        notes=gr.Textbox(label="Observations et corrections",lines=3)
        reviewed=gr.Checkbox(value=False,label="J’ai visionné et examiné la phase sélectionnée.")
        result=gr.JSON(label="Avis")
        proof=gr.File(label="Rapport de qualification",interactive=False)
        def review(k,j,n,note,ok,*values):
            r,path=reg.review(k,j,n,note,list(values),ok);return r,path,reg.status(k,j),False
        gr.Button("Enregistrer l’avis pédagogique").click(review,[project,mission,phase,notes,reviewed,*checks],[result,proof,overview,reviewed],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        video.change(lambda:False,outputs=reviewed,api_visibility="private")
        def reset():return None,None,None,None,None,False,"",*[None for _ in checks]
        phase.change(reset,outputs=[video,subtitles,report,result,proof,reviewed,notes,*checks],api_visibility="private")
        mission.change(reset,outputs=[video,subtitles,report,result,proof,reviewed,notes,*checks],api_visibility="private")
        gr.Markdown("### 3 · Approuver le parcours complet\nChaque phase doit recevoir un avis favorable. Le parcours devient disponible dans Espace apprenant. Les anciennes versions restent conservées.")
        publish_ok=gr.Checkbox(value=False,label="J'approuve la leçon complète et sa banque d’exercices.")
        release=gr.Textbox(label="Identifiant du parcours approuvé",interactive=False)
        mission.change(lambda:(False,""),outputs=[publish_ok,release],api_visibility="private")
        gr.Button("Créer le parcours apprenant",variant="primary").click(lambda k,j,o:reg.publish(k,j,o)["id"],[project,mission,publish_ok],release,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
