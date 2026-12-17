"""Atelier de diagnostic ; aucune connexion réseau automatique."""
import hybride
import serveur_hybride


def installer(gr):
    with gr.Tab("Moteurs et GPU", id="hybrid"):
        gr.Markdown("### Ressources de calcul\nLe studio conserve ses ateliers. "
                    "Les images peuvent utiliser CPU, GPU local ou serveur privé. "
                    "Le montage propose un encodage matériel facultatif. "
                    "Les autres moteurs conservent leurs réglages existants.")
        diagnostic = gr.JSON(label="Diagnostic de cet ordinateur")
        gr.Button("Analyser mon matériel", variant="primary").click(
            hybride.report, outputs=diagnostic, api_visibility="private")
        gr.Markdown("### Serveur privé facultatif\nConfigurez EBOULE_WORKER_URL et "
                    "EBOULE_WORKER_TOKEN dans l'environnement local. "
                    "Aucun jeton n'est affiché. Le serveur doit être installé séparément.")
        consent = gr.Checkbox(value=False, label="Autoriser la connexion de diagnostic au serveur configuré.")
        status = gr.JSON(label="État du serveur")
        def verify(ok):
            try:
                return serveur_hybride.health(ok)
            except (OSError, ValueError) as exc:
                return {"etat": "Connexion non établie", "detail": type(exc).__name__}
        gr.Button("Vérifier le serveur").click(verify, consent, status, api_visibility="private")
