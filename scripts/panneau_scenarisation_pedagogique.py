"""Préparation du tournage pédagogique et réutilisation des modèles."""
import scenarisation_pedagogique as s
import studio_pedagogique as p
import cinema_agents as cinema
import casting_heritage as cast

def installer(gr):
    with gr.Tab("Scénarisation de classe",id="classe-storyboard"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>De la fiche à la classe.</h2><p>Préparer les plans, les temps de recherche et les dialogues sans réécrire la leçon validée.</p></div>')
        with gr.Accordion("Bibliothèque des modèles pédagogiques validés",open=False):
            library=gr.JSON(value=s.model_library,label="Canevas par discipline et niveau")
            source=gr.Dropdown([],label="Modèle issu d'une fiche validée")
            title=gr.Textbox(label="Nouvelle leçon")
            course=gr.File(label="Nouveau cours",type="filepath",file_types=[".docx",".pdf",".txt",".md"])
            ok=gr.Checkbox(value=False,label="Autoriser la copie locale du modèle pour cette leçon.")
            reuse_result=gr.Textbox(label="Nouveau projet",interactive=False)
            def refresh():
                lib=s.model_library()
                return lib,gr.update(choices=[(x["discipline"]+" · "+x["level"]+" · "+x["title"],x["project"]) for x in lib])
            gr.Button("Actualiser les modèles").click(refresh,outputs=[library,source],api_visibility="private")
            gr.Button("Réutiliser ce modèle").click(lambda k,t,c,o:s.reuse(k,t,c,o)["id"],[source,title,course,ok],reuse_result,api_visibility="private")
        project=gr.Dropdown([],label="Fiche pédagogique validée")
        room=gr.Dropdown([("Décor à choisir","")],value="",label="Référence de salle de classe")
        def projects():return gr.update(choices=[(r["title"],r["project"]) for r in s.model_library()])
        gr.Button("Actualiser les projets").click(projects,outputs=project,api_visibility="private")
        def rooms(k):
            if not k:return gr.update(choices=[("Décor à choisir","")],value="")
            return gr.update(choices=[("Décor à choisir",""),*[(x["name"],x["file"]) for x in s.approved(k)["sources"] if x["role"]=="salle_classe"]],value="")
        project.change(rooms,project,room,api_visibility="private")
        teacher=gr.Radio(["Enseignant","Enseignante"],value="Enseignant",label="Rôle principal")
        with gr.Row():
            pace=gr.Slider(90,180,value=125,step=5,label="Débit prévu (mots/minute)")
            thinking=gr.Slider(3,30,value=8,step=1,label="Temps de recherche (s)")
        consent=gr.Checkbox(value=False,label="Autoriser la préparation locale du scénario.")
        draft=gr.Code(language="json",label="Storyboard structuré",interactive=False)
        overview=gr.Markdown("Aucun storyboard.")
        timeline=gr.Dataframe(headers=["Plan","Phase","Intervenant","Action","Durée estimée (s)","Texte"],datatype=["number","number","str","str","number","str"],interactive=False,wrap=True)
        def prepare(*args):
            import json
            raw=s.prepare(*args);x=json.loads(raw)
            return raw,f"**{len(x['shots'])} plans · {x['estimated_seconds']:.1f} s estimées.** Aucun film généré.",[[v["id"],v["phase"],v["role"],v["action"],v["frames"]/25,v["texte"]] for v in x["shots"]],""
        path=gr.Textbox(label="Storyboard validé (référence locale)",interactive=False)
        gr.Button("Construire le storyboard",variant="primary").click(prepare,[project,teacher,room,pace,thinking,consent],[draft,overview,timeline,path],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        confirmed=gr.Checkbox(value=False,label="J'ai vérifié les questions, réponses, activités et temps de recherche.")
        gr.Button("Valider le storyboard").click(lambda k,d,o:s.validate(k,d,o)[1],[project,draft,confirmed],path,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>Préparer les répliques filmées</h3><p>Le moteur cinéma produit uniquement les répliques parlées de la phase. Les gestes, la prise de notes, le décor collectif et les exercices ne sont pas encore animés automatiquement.</p></div>')
        phase=gr.Number(value=1,minimum=1,maximum=8,precision=0,label="Phase")
        voices=[]
        portraits=[]
        for role in ("Enseignant","Élève A","Élève B"):
            with gr.Row():
                voices.append(gr.Dropdown([],label=role+" — voix adulte autorisée"))
                portraits.append(gr.Image(type="filepath",label=role+" — portrait fictif ou autorisé"))
        profile=gr.Dropdown([],label="Profil cinéma local")
        def engines():
            return (*[gr.update(choices=cast.choices()) for _ in voices],gr.update(choices=cinema.profiles()))
        gr.Button("Actualiser les voix et moteurs").click(engines,outputs=[*voices,profile],api_visibility="private")
        rights=gr.Checkbox(value=False,label="Confirmer les droits sur les voix adultes et les portraits. Aucun clonage vocal de mineur.")
        job=gr.Textbox(label="Identifiant de la mission cinéma",interactive=False)
        def batch(k,p,n,*args):
            vs=list(args[0:3]);ps=list(args[3:6]);profile,ok=args[6:]
            return s.cinema_batch(k,p,n,vs,ps,profile,ok)
        gr.Button("Préparer le lot cinéma",variant="primary").click(batch,[project,path,phase,*voices,*portraits,profile,rights],job,api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Markdown("Le lot est enregistré dans Cinéma animé. Actualisez les missions et lancez ou reprenez le calcul depuis cet atelier. La limite de deux minutes et douze répliques par lot s'applique.")
