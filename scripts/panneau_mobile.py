"""Administration locale des vidéos présentées au client Web."""
import validation_mobile as v
import file_missions as q
import mobile_runtime as runtime

def installer(gr):
    with gr.Tab("Validation mobile",id="mobile-review"):
        gr.Markdown("### Publier un produit fini pour visionnage distant\nSeules les copies explicitement publiées sont accessibles. L'approbation distante doit être appliquée localement à la même empreinte. Démarrez le serveur privé ci-dessous.")
        with gr.Accordion("Démarrer le pilotage privé Web / iPhone / Android", open=False):
            gr.Markdown("Le mode local est un essai sur ce poste. Pour un autre appareil, choisissez HTTPS avec un certificat reconnu. Aucun tunnel public n’est créé.")
            mode=gr.Radio([("Essai local","local"),("Réseau privé HTTPS","tls")],value="local",label="Mode")
            host=gr.Textbox(label="Adresse IPv4 de ce poste (HTTPS)",placeholder="192.168.x.x")
            port=gr.Number(value=7864,precision=0,label="Port")
            cert=gr.Textbox(label="Chemin du certificat TLS (HTTPS)")
            key=gr.Textbox(label="Chemin de la clé TLS (HTTPS)")
            consent_server=gr.Checkbox(value=False,label="Autoriser le démarrage de ce serveur privé.")
            address=gr.Textbox(label="Adresse du client",interactive=False)
            token=gr.Textbox(label="Jeton temporaire à saisir sur votre appareil",type="password",interactive=False)
            server_status=gr.Textbox(label="État du serveur",interactive=False)
            def start(*args):
                try:return (*runtime.start(*args),False)
                except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from None
            gr.Button("Démarrer le pilotage",variant="primary").click(start,[mode,host,port,cert,key,consent_server],[address,token,server_status,consent_server],api_visibility="private")
            gr.Button("Arrêter et révoquer le jeton").click(runtime.stop,outputs=[address,token,server_status],api_visibility="private")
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
