import conseil_qualite as quality
import revision_ciblee as revision
import planificateur_ia as planner

def installer(gr):
    with gr.Tab("Conseil de qualification",id="conseil-qualite"):
        gr.Markdown("### Contrôle audiovisuel indépendant\nDécodage réel, durée, niveau sonore, images sombres ou similaires. Le modèle de vision local facultatif examine cinq images seulement : son avis n'est pas une homologation culturelle, biométrique ou labiale.")
        video=gr.Video(label="Vidéo à contrôler")
        model=gr.Dropdown([],label="Modèle Ollama local compatible vision (facultatif)",allow_custom_value=False)
        def models():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Actualiser les modèles locaux").click(models,outputs=model,api_visibility="private")
        brief=gr.Textbox(label="Brief artistique et critères de continuité",lines=4,max_length=2000)
        consent=gr.Checkbox(value=False,label="Autoriser l'analyse locale, y compris les images si un modèle est sélectionné.")
        report=gr.JSON(label="Avis et mesures")
        file=gr.File(label="Rapport JSON",interactive=False)
        gr.Button("Contrôler la production",variant="primary").click(quality.inspect_video,[video,model,brief,consent],[report,file],api_visibility="private",concurrency_limit=1)
        gr.Markdown("### Correction ciblée\nRemplacer un intervalle par une nouvelle séquence déjà produite. Base MP4 à 25 i/s avec audio AAC. Le flux audio est conservé ; les plans vidéo sont réencodés. L'original n'est jamais modifié.")
        replacement=gr.Video(label="Plan de remplacement")
        start=gr.Number(value=0,minimum=0,label="Début en secondes")
        end=gr.Number(value=2,minimum=0,label="Fin en secondes")
        revise_ok=gr.Checkbox(value=False,label="Autoriser la création d'une version distincte avec ces médias.")
        revised=gr.Video(label="Nouvelle version",interactive=False)
        changes=gr.JSON(label="Comparaison des empreintes et intervalle")
        evidence=gr.File(label="Rapport de révision",interactive=False)
        gr.Button("Créer la version corrigée").click(revision.replace,[video,replacement,start,end,revise_ok],[revised,changes,evidence],api_visibility="private",concurrency_limit=1,trigger_mode="once")
