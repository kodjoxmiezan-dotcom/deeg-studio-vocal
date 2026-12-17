import cloudflare_gratuit as cf
def installer(gr):
    with gr.Tab("Ressources gratuites",id="ressources-gratuites"):
        gr.Markdown("### Cloudflare Workers AI — essai manuel facultatif\nDésactivé sans configuration privée et confirmation quotidienne du plan Free. Le plafond local est de trois tentatives par jour, pas un compteur de Neurons. Le plan du fournisseur doit interdire les dépenses ; le studio ne peut pas vérifier ce plan. Aucun média privé transmis, aucun repli commercial.")
        status=gr.JSON(value=cf.status,label="État du garde-fou")
        gr.Button("Actualiser").click(cf.status,outputs=status,api_visibility="private")
        prompt=gr.Textbox(label="Description non confidentielle",max_length=500)
        consent=gr.Checkbox(value=False,label="J'autorise l'envoi de cette description et ai vérifié le plan Free sans facturation.")
        result=gr.Image(label="Image produite",interactive=False)
        def run(p,ok):
            try:return cf.image(p,ok),cf.status(),False
            except Exception as exc:raise gr.Error(str(exc)) from None
        gr.Button("Générer une image",variant="primary").click(run,[prompt,consent],[result,status,consent],api_visibility="private",concurrency_limit=1)
