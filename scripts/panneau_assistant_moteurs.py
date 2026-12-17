import assistant_moteurs as a
import planificateur_ia as planner
import casting_heritage as casting

def installer(gr):
    with gr.Tab("Installation et qualification",id="assistant-moteurs"):
        gr.Markdown("### Assistant de mise en service\nLe diagnostic ne télécharge rien et ne lance aucune génération. Les instructions pointent vers les sources des moteurs ; installation et licences à vérifier. Aucun service payant automatique.")
        net=gr.Checkbox(value=False,label="Autoriser la vérification des services locaux (boucle locale seulement).")
        run=gr.Button("Analyser cet ordinateur",variant="primary")
        report=gr.JSON(label="Diagnostic et instructions")
        file=gr.File(label="Rapport JSON",interactive=False)
        run.click(a.report,net,[report,file],api_visibility="private",concurrency_limit=1)
        gr.Markdown("### Essai de fonctionnement réel\nChoisissez un moteur déjà installé. Les essais utilisent les ressources du poste ; aucun téléchargement ou repli volontaire. Les références vocales restent locales.")
        kind=gr.Radio([("Montage FFmpeg","ffmpeg"),("Scénario Ollama","ollama"),("Image SD-Turbo","sd"),("Voix Chatterbox","chatterbox")],value="ffmpeg",label="Essai")
        model=gr.Dropdown([],label="Modèle Ollama local")
        voice=gr.Dropdown(casting.choices(),label="Voix autorisée")
        def refresh():
            try:models=planner.models()
            except Exception:models=[]
            return gr.update(choices=models),gr.update(choices=casting.choices())
        gr.Button("Actualiser les modèles et voix locales").click(refresh,outputs=[model,voice],api_visibility="private")
        consent=gr.Checkbox(value=False,label="J'autorise l'essai local choisi, y compris l'utilisation de la voix sélectionnée.")
        test=gr.Button("Produire un échantillon réel",variant="primary")
        result=gr.JSON(label="Résultat de qualification")
        output=gr.File(label="Échantillon produit",interactive=False)
        evidence=gr.File(label="Rapport de qualification",interactive=False)
        test.click(a.smoke,[kind,model,voice,consent],[result,output,evidence],api_visibility="private",concurrency_limit=1,trigger_mode="once")
