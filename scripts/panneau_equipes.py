"""Client collaboratif et administration strictement locale."""
import os
import equipes as e
import serveur_equipes as api
import projets_montage as pm

def installer(gr):
    with gr.Tab("Équipes et versions",id="equipes"):
        gr.Markdown("### Administration locale du serveur\nTous les membres actifs accèdent aux espaces de ce serveur de confiance. Les lecteurs ne publient pas. Ne partagez jamais cette interface Gradio sur le réseau.")
        with gr.Accordion("Administration locale",open=False):
            name=gr.Textbox(label="Nom du collaborateur")
            role=gr.Radio(sorted(e.ROLES),value="lecteur",label="Rôle")
            add=gr.Button("Créer un accès individuel")
            issued=gr.Textbox(label="Jeton à transmettre en privé (affiché une fois)",interactive=False,type="password")
            members=gr.JSON(value=e.members,label="Membres")
            member=gr.Textbox(label="Identifiant du membre à révoquer")
            revoke=gr.Button("Révoquer ce membre")
            ok=gr.Checkbox(value=False,label="Confirmer la révocation")
            title=gr.Textbox(label="Nom du nouvel espace")
            create=gr.Button("Créer l'espace")
            local=gr.JSON(value=e.workspaces,label="Espaces locaux")
            def add_one(n,r):
                x=e.add_member(n,r);return x["jeton"],e.members()
            def remove(k,confirm):
                if not confirm:raise gr.Error("Confirmez la révocation.")
                e.revoke_member(k);return e.members(),False
            def new(t):
                e.create_workspace(t);return e.workspaces()
            add.click(add_one,[name,role],[issued,members],api_visibility="private")
            revoke.click(remove,[member,ok],[members,ok],api_visibility="private")
            create.click(new,title,local,api_visibility="private")
        gr.Markdown("### Synchronisation avec un serveur d'équipe\nAprès avoir reçu une révision, modifiez votre copie dans Montage et enregistrez une nouvelle version. Une publication concurrente est refusée ; rapprochez manuellement les changements avant une nouvelle publication.")
        base=gr.Textbox(label="Adresse HTTPS")
        token=gr.Textbox(type="password",label="Jeton individuel")
        discover=gr.Button("Consulter les espaces")
        workspace=gr.Dropdown([],label="Espace")
        refresh=gr.Button("Consulter l'historique")
        revision=gr.Dropdown([],label="Révision de départ (initial si espace vide)")
        history=gr.JSON(label="Historique")
        version=gr.Dropdown(pm.versions(),label="Version locale à publier")
        reload=gr.Button("Actualiser les versions locales")
        consent=gr.Checkbox(value=False,label="J'autorise le partage des médias et fais confiance au serveur.")
        with gr.Row():
            download=gr.Button("Recevoir la révision")
            publish=gr.Button("Publier une nouvelle révision",variant="primary")
        status=gr.Textbox(label="État",interactive=False)
        def ca():return os.getenv("EBOULE_SHARE_CA") or None
        def list_remote(b,t):
            return gr.update(choices=[(x["title"],x["id"]) for x in api.catalogue(b,t,ca())],value=None)
        def get_history(b,t,w):
            h=api.history(b,t,w,ca())
            choices=[(x["id"][-8:]+" · "+x["author_name"],x["id"]) for x in h["revisions"]]
            if not choices:choices=[("Initial","initial")]
            return h,gr.update(choices=choices,value=None)
        def receive(b,t,w,r,ok):
            if not r or r=="initial":raise gr.Error("Sélectionnez une révision existante.")
            k=api.receive(b,t,w,r,ok,ca())
            return "Copie reçue : "+k,gr.update(choices=pm.versions(),value=k),False
        def send(b,t,w,r,v,ok):
            if not r:raise gr.Error("Sélectionnez explicitement la révision de départ.")
            try:
                x=api.publish(b,t,w,None if r=="initial" else r,v,ok,ca())
                return "Révision publiée : "+x["id"],False
            except e.Conflict:
                return "Conflit : votre copie est conservée. Consultez l'historique et rapprochez les changements.",False
            except Exception as exc:
                raise gr.Error("Publication non confirmée : "+type(exc).__name__) from None
        discover.click(list_remote,[base,token],workspace,api_visibility="private")
        refresh.click(get_history,[base,token,workspace],[history,revision],api_visibility="private")
        reload.click(lambda:gr.update(choices=pm.versions()),outputs=version,api_visibility="private")
        download.click(receive,[base,token,workspace,revision,consent],[status,version,consent],api_visibility="private")
        publish.click(send,[base,token,workspace,revision,version,consent],[status,consent],api_visibility="private")
