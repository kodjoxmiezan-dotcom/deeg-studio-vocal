"""Atelier local des personnages et de la chorégraphie."""
import personnages_prives as actors
import choregraphie as dance
import direction_africaine as da

def installer(gr):
    with gr.Tab("Personnages et danse",id="danse"):
        gr.Markdown("### Bibliothèque visuelle privée\nEnregistrez un personnage puis ses variantes vestimentaires autorisées. Le contrôle d'identité entre images est visuel et humain. Privilégiez les personnages africains, notamment ivoiriens.")
        name=gr.Textbox(label="Nom du personnage")
        kind=gr.Dropdown(da.choices("characters"),label="Fiche artistique")
        ok=gr.Checkbox(value=False,label="Je dispose des droits sur ce personnage.")
        create=gr.Button("Créer la fiche")
        actor=gr.Dropdown(actors.choices(),label="Personnage enregistré")
        outfit=gr.Dropdown(da.choices("outfits"),label="Tenue de la nouvelle variante")
        portrait=gr.Image(type="filepath",label="Image en pied de la variante")
        variant_ok=gr.Checkbox(value=False,label="J'ai vérifié les droits, la tenue et la continuité du personnage.")
        save=gr.Button("Enregistrer la variante")
        report=gr.JSON(label="Fiche")
        selected=gr.Dropdown([],label="Variante approuvée pour la danse")
        preview=gr.Image(label="Référence sélectionnée",interactive=False)
        def create_actor(n,k,consent):
            key=actors.create(n,k,consent)
            return gr.update(choices=actors.choices(),value=key),actors.load(key),False
        def variants(key):
            return gr.update(choices=actors.variants(key),value=None),actors.load(key) if key else {}
        def save_variant(k,o,p,consent):
            return actors.variant(k,o,p,consent),gr.update(choices=actors.variants(k),value=o),False
        create.click(create_actor,[name,kind,ok],[actor,report,ok],api_visibility="private")
        actor.change(variants,actor,[selected,report],api_visibility="private")
        save.click(save_variant,[actor,outfit,portrait,variant_ok],[report,selected,variant_ok],api_visibility="private")
        selected.change(lambda a,o:str(actors.resolve(a,o)) if a and o else None,[actor,selected],preview,api_visibility="private")
        gr.Markdown("### Animation musicale\nUn profil ComfyUI local audio + image de purpose dance est requis. Aucun moteur commercial ni image fixe de remplacement.")
        music=gr.Audio(type="filepath",label="Musique autorisée")
        start=gr.Number(value=0,label="Début de l'extrait (s)",minimum=0)
        duration=gr.Slider(5,30,step=1,value=10,label="Durée (s)")
        profile=gr.Dropdown(dance.profiles(),label="Profil local de danse")
        gr.Button("Actualiser les profils").click(lambda:gr.update(choices=dance.profiles()),outputs=profile,api_visibility="private")
        brief=gr.Textbox(label="Consigne de mouvement",max_length=700)
        consent=gr.Checkbox(value=False,label="J'autorise l'utilisation locale de ces médias et ai vérifié le profil sans API payante.")
        launch=gr.Button("Lancer la chorégraphie",variant="primary")
        job=gr.Dropdown(dance.jobs(),label="Missions")
        poll=gr.Button("Consulter / récupérer le résultat")
        check=gr.Checkbox(value=False,label="J'ai visionné et approuvé le rythme, l'identité, les vêtements et les mouvements.")
        approve=gr.Button("Valider le clip")
        status=gr.JSON(label="Rapport technique")
        video=gr.Video(label="Clip à valider",interactive=False)
        def show(r):return r,r.get("output")
        def run(*a):
            k=dance.create(*a)
            return gr.update(choices=dance.jobs(),value=k),*show(dance.execute(k))
        launch.click(run,[actor,selected,music,start,duration,profile,brief,consent],[job,status,video],api_visibility="private",concurrency_id="dance",concurrency_limit=1,trigger_mode="once")
        poll.click(lambda k:show(dance.execute(k)),job,[status,video],api_visibility="private",concurrency_id="dance",concurrency_limit=1)
        approve.click(lambda k,ok:show(dance.validate(k,ok)),[job,check],[status,video],api_visibility="private",concurrency_id="dance",concurrency_limit=1)
