"""Administration locale des vidéos présentées au client Web."""
import validation_mobile as v
import file_missions as q

def installer(gr):
    with gr.Tab("Validation mobile",id="mobile-review"):
        gr.Markdown("### Publier un produit fini pour visionnage distant\nSeules les copies explicitement publiées sont accessibles. L'approbation distante doit être appliquée localement à la même empreinte. Démarrez le serveur HTTPS séparément.")
        kind=gr.Radio([("Clip","creative"),("Cinéma","cinema")],value="creative",label="Production")
        mission=gr.Dropdown([],label="Mission terminée")
        refresh=gr.Button("Actualiser les missions")
        title=gr.Textbox(label="Titre public dans l'espace privé")
        consent=gr.Checkbox(value=False,label="J'autorise la consultation distante de la vidéo et de son audio.")
        publish=gr.Button("Publier",variant="primary")
        report=gr.JSON(value=v.items,label="Publications et décisions")
        refresh_reviews=gr.Button("Actualiser les décisions")
        review=gr.Textbox(label="Identifiant de publication")
        confirmed=gr.Checkbox(value=False,label="Confirmer l'action locale sur cette publication.")
        apply=gr.Button("Appliquer l'approbation")
        revoke=gr.Button("Retirer la publication")
        status=gr.Textbox(label="État",interactive=False)
        def choices(k):
            mod=q.module(k)
            ids=mod.list_missions() if k=="creative" else mod.jobs()
            result=[]
            for key in ids:
                try:
                    r=mod.read(key)
                    if r["state"] in ("a_valider","valide"):
                        result.append((r["brief"][:75]+" · "+key[-6:],key))
                except (ValueError,OSError,KeyError,TypeError):continue
            return gr.update(choices=result,value=None)
        def action(fn,*args):
            try:return fn(*args),v.items(),False
            except Exception as exc:raise gr.Error(str(exc)) from None
        refresh.click(choices,kind,mission,api_visibility="private")
        kind.change(choices,kind,mission,api_visibility="private")
        publish.click(lambda *a:action(v.publish,*a),[kind,mission,title,consent],[status,report,consent],api_visibility="private")
        refresh_reviews.click(v.items,outputs=report,api_visibility="private")
        apply.click(lambda *a:action(v.apply,*a),[review,confirmed],[status,report,confirmed],api_visibility="private")
        revoke.click(lambda *a:action(v.revoke,*a),[review,confirmed],[status,report,confirmed],api_visibility="private")
