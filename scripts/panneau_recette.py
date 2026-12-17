import recette_studio as recipe

def installer(gr):
    with gr.Tab("Recette générale",id="recette-studio"):
        gr.Markdown("### Dossier de qualification du poste\nAprès les essais dans Installation et qualification, associez chaque rapport JSON à son échantillon réel. Le contrôle vérifie les empreintes ; il ne certifie pas le moteur ni la qualité artistique. Aucun média n'est transmis hors du poste.")
        fields=[]
        for kind,label in recipe.REQUIRED.items():
            with gr.Row():
                fields.append(gr.File(label=label+" — rapport",file_types=[".json"],type="filepath"))
                fields.append(gr.File(label=label+" — échantillon",type="filepath"))
        consent=gr.Checkbox(value=False,label="Autoriser le contrôle local des preuves.")
        result=gr.JSON(label="État des preuves et essais restants")
        file=gr.File(label="Rapport consolidé",interactive=False)
        gr.Button("Vérifier les preuves",variant="primary").click(recipe.evaluate,[consent,*fields],[result,file],api_visibility="private",concurrency_limit=1)
