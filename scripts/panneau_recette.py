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
        summary=gr.Markdown("Aucune preuve vérifiée.")
        table=gr.Dataframe(headers=["Essai","État"],datatype=["str","str"],interactive=False,wrap=True)
        with gr.Accordion("Rapport complet",open=False):
            result=gr.JSON(label="État des preuves et essais restants")
        file=gr.File(label="Rapport consolidé",interactive=False)
        def evaluate(*args):
            r,p=recipe.evaluate(*args)
            names={"preuve_fichier_coherente":"Fichier et rapport concordants","non_confirme":"Non confirmé","a_realiser":"À réaliser"}
            rows=[[x["test"],names.get(x["etat"],x["etat"])] for x in r["preuves"]]
            rows.extend([x,"À qualifier sur le poste"] for x in r["autres_essais_a_qualifier"])
            return f"**{r['preuves_coherentes']}/{len(recipe.REQUIRED)} preuves concordantes.** Recette générale non homologuée.",rows,r,p
        gr.Button("Vérifier les preuves",variant="primary").click(evaluate,[consent,*fields],[summary,table,result,file],api_visibility="private",concurrency_limit=1)
