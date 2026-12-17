"""Atelier d'échanges entre installations de confiance."""
import os
import collaboration as share
import projets_montage as pm

def installer(gr):
    with gr.Tab("Collaboration",id="collaboration"):
        gr.Markdown("### Échanger des projets modifiables\nPubliez uniquement une version enregistrée et autorisée. Le partage inclut les médias du montage, y compris les pistes audio. Le serveur réseau est démarré séparément par l'administrateur. Une copie reçue reste indépendante ; pas encore de coédition simultanée.")
        version=gr.Dropdown(pm.versions(),label="Version locale")
        refresh=gr.Button("Actualiser les versions")
        consent=gr.Checkbox(value=False,label="J'autorise les collaborateurs à recevoir tous les médias de cette version.")
        publish=gr.Button("Publier la version",variant="primary")
        local=gr.JSON(value=share.catalogue,label="Partages publiés")
        key=gr.Textbox(label="Identifiant de partage à retirer")
        revoke_ok=gr.Checkbox(value=False,label="Confirmer le retrait")
        revoke=gr.Button("Retirer le partage")
        status=gr.Textbox(label="État",interactive=False)
        gr.Markdown("### Recevoir un projet d'un autre studio\nHTTPS avec certificat vérifié obligatoire entre appareils. Le jeton n'est pas conservé par cet atelier.")
        address=gr.Textbox(label="Adresse HTTPS du studio partenaire")
        secret=gr.Textbox(type="password",label="Jeton privé d'accès")
        discover=gr.Button("Consulter les projets partagés")
        remote=gr.Dropdown([],label="Projet distant")
        receive_ok=gr.Checkbox(value=False,label="Je fais confiance au serveur et aux médias du projet.")
        receive=gr.Button("Recevoir une copie modifiable")
        def publish_version(k,ok):
            try:
                item=share.publish(k,ok)
                return share.catalogue(),"Partage publié : "+item["id"],False
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        def remove(k,ok):
            try:
                msg=share.revoke(k,ok)
                return share.catalogue(),msg,False
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        def discover_remote(base,token):
            try:
                rows=share.remote_catalogue(base,token,os.getenv("EBOULE_SHARE_CA"))
                return gr.update(choices=[(x["title"]+" · "+str(x["size"])+" octets · "+x["id"][-6:],x["id"]) for x in rows])
            except Exception as exc:
                raise gr.Error("Catalogue inaccessible : "+type(exc).__name__) from None
        def receive_version(base,token,k,ok):
            try:
                received=share.receive(base,token,k,ok,os.getenv("EBOULE_SHARE_CA"))
                return "Copie reçue : "+received+". Ouvrez-la dans Montage.",gr.update(choices=pm.versions(),value=received),False,""
            except Exception as exc:
                raise gr.Error("Réception non terminée : "+type(exc).__name__) from None
        refresh.click(lambda:gr.update(choices=pm.versions()),outputs=version,api_visibility="private")
        publish.click(publish_version,[version,consent],[local,status,consent],api_visibility="private",concurrency_limit=1)
        revoke.click(remove,[key,revoke_ok],[local,status,revoke_ok],api_visibility="private",concurrency_limit=1)
        discover.click(discover_remote,[address,secret],remote,api_visibility="private")
        receive.click(receive_version,[address,secret,remote,receive_ok],[status,version,receive_ok,secret],api_visibility="private",concurrency_limit=1)
