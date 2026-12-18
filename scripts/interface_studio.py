"""Interface française locale pour Éboulé Studio.

L'interface écoute UNIQUEMENT sur 127.0.0.1 ; les références vocales ne sont
jamais envoyées vers GitHub. La première génération nécessite les poids
Chatterbox installés/téléchargés par le moteur (connexion Internet initiale).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

from produire_voix_video_locale import produire, verifier_texte
from preparer_reference_video import preparer

OUTPUT = ROOT / "sorties-video-local"
TEXTE_DEFAUT = (
    "Bienvenue dans ATHÉNÉE, votre espace de formation. "
    "Ensemble, développons une école plus équitable et inclusive."
)


def _chemin(source: str | None) -> Path:
    if not source:
        raise ValueError("Sélectionnez d'abord la vidéo ou le fichier audio de référence.")
    chemin = Path(source).expanduser().resolve()
    if not chemin.is_file():
        raise FileNotFoundError("Enregistrement de référence introuvable.")
    return chemin


def diagnostiquer(source: str | None, texte: str, debut: float, vitesse: int) -> dict:
    """Préparation sans modèle de synthèse, résultat exploitable dans l'interface."""
    try:
        resultat = produire(
            source=_chemin(source),
            sortie=OUTPUT,
            texte=verifier_texte(texte),
            debut=float(debut),
            vitesse=int(vitesse),
            diagnostic=True,
        )
        return {"etat": "Référence validée techniquement", **resultat,
                "controle_humain": "Écouter la source : une seule voix et aucune musique."}
    except Exception as exc:
        return {"etat": "Échec du diagnostic", "erreur": str(exc)}



def previsualiser_reference(source: str | None, debut: float) -> tuple[str, str | None, dict]:
    """Écouter les 10 secondes qui serviront à la synthèse vocale."""
    sortie = OUTPUT / "reference_previsualisation.wav"
    sortie.unlink(missing_ok=True)
    try:
        chemin = _chemin(source)
        stats = preparer(chemin, sortie, float(debut), 10.0)
        return (
            "✅ Extrait préparé. Écoutez-le pour vérifier l'absence de musique, de bruit et de voix concurrentes.",
            str(sortie),
            {"extrait_secondes": round(stats["duree_secondes"], 2),
             "niveau_rms": round(stats["rms_normalise"], 4),
             "part_ecretee": round(stats["part_ecretee"], 6),
             "controle": "La qualité de la voix doit être évaluée à l'écoute."},
        )
    except Exception as exc:
        return "❌ Prévisualisation impossible : " + str(exc), None, {}


def generer(
    source: str | None,
    texte: str,
    debut: float,
    vitesse: int,
    consentement: bool,
    voix_preferentielle: bool = False,
    style_personnel: str = "calme",
) -> tuple[str, str | None, list[str], dict]:
    """Synthétise à partir d'une référence privée ; aucune voix source exportée."""
    if not consentement:
        return ("⚠️ Confirmez que vous disposez des droits nécessaires pour "
                "reproduire cette voix.", None, [], {})
    try:
        texte = verifier_texte(texte)
        if voix_preferentielle:
            import voix_privee
            from qualification_voix import choose
            source = str(voix_privee.preferred(choose(texte, style_personnel)))
            debut = 0.0
        resultat = produire(
            source=_chemin(source),
            sortie=OUTPUT,
            texte=texte,
            debut=float(debut),
            vitesse=int(vitesse),
            autorisation=True,
        )
    except Exception as exc:
        return ("❌ Génération impossible : " + str(exc), None, [], {})
    wav = OUTPUT / "DEEG_voix_video.wav"
    fichiers = [
        OUTPUT / "DEEG_voix_video.mp3",
        wav,
        OUTPUT / "DEEG_voix_video.srt",
        OUTPUT / "rapport.json",
        OUTPUT / "texte_narre.txt",
    ]
    if not all(p.is_file() for p in fichiers):
        return ("❌ Sorties incomplètes. Vérifiez le journal de génération.",
                None, [], resultat)
    return (
        "✅ **Essai créé.** Écoutez le résultat puis contrôlez le timbre, "
        "les intonations et la prononciation. Les sous-titres SRT sont estimatifs.",
        str(wav),
        [str(p) for p in fichiers],
        resultat,
    )


def creer_interface():
    """Chargement différé de Gradio : tests et diagnostic CLI sans dépendance UI."""
    # Un « # » dans TEMP tronque les liens de prévisualisation du navigateur.
    os.environ.setdefault("GRADIO_TEMP_DIR", str(ROOT / ".cache-studio"))
    import gradio as gr
    import styles_voix

    source_initiale = os.getenv("DEEG_REFERENCE_INITIALE", "").strip()
    if source_initiale and not Path(source_initiale).is_file():
        source_initiale = ""
    import tableau
    import navigation_studio as nav
    with gr.Blocks(title="Éboulé Studio") as demo:
        gr.HTML('<header class="signature"><b>é</b><div><h1>Éboulé Studio</h1>'
                '<span>Voix, image, musique et vidéo</span></div></header>')
        with gr.Row(elem_classes=["studio-shell"]):
            controls=nav.navigation(gr)
            with gr.Column(scale=4,min_width=300,elem_classes=["studio-main"]):
                with gr.Tabs(selected="home",elem_id="studio-workspace") as tabs:
                    with gr.Tab("Accueil", id="home"):
                        library_button = nav.accueil(gr, tabs)
                    import atelier_montage
                    atelier_montage.installer(gr)
                    with gr.Tab("Voix et narration", id="voix"):
                        gr.Markdown(
                            "**Mode local uniquement :** la vidéo de référence reste sur votre "
                            "ordinateur. Le premier usage peut nécessiter le téléchargement "
                            "du modèle Chatterbox Multilingual V3. "
                            "**Aucun modèle indépendant n'est entraîné.**"
                        )
                        with gr.Row():
                            with gr.Column(scale=1):
                                audio = gr.File(
                                    label="1. Sélectionner la vidéo originale (20 s) ou un fichier audio",
                                    file_types=[".mp4", ".mov", ".wav", ".mp3", ".m4a", ".aac"],
                                    type="filepath",
                                    value=source_initiale or None,
                                )
                                debut = gr.Slider(0, 60, value=0, step=1,
                                                  label="Début de l'extrait de référence (10 s)")
                                vitesse = gr.Slider(60, 130, value=85, step=5,
                                                    label="Vitesse de lecture (%)")
                                voix_preferentielle = gr.Checkbox(value=bool(styles_voix.available()), label="Utiliser ma voix préférentielle enregistrée")
                                style_personnel = gr.Radio([("Automatique","auto"),("Calme et posée","calme"),("Animateur de jeu","animation")],value="auto",label="Style de ma voix")
                                consentement = gr.Checkbox(
                                    label="Je dispose des droits nécessaires pour reproduire cette voix.",
                                    value=False,
                                )
                            with gr.Column(scale=2):
                                texte = gr.Textbox(
                                    label="2. Texte de la narration (500 caractères maximum)",
                                    lines=5, max_lines=8, value=TEXTE_DEFAUT,
                                    max_length=500,
                                )
                                with gr.Row():
                                    btn_diagnostic = gr.Button("🔍 Vérifier la référence")
                                    btn_previsualisation = gr.Button("▶ Écouter les 10 secondes choisies")
                                    btn_generer = gr.Button("🎧 Générer la narration", variant="primary")
                                resultat = gr.Markdown("Lancez un diagnostic ou la synthèse.")
                                diagnostic = gr.JSON(label="Rapport technique")
                                previsualisation = gr.Audio(label="Référence choisie : écouter avant génération", interactive=False)
                        with gr.Row():
                            ecoute = gr.Audio(label="Écouter la narration produite",
                                              interactive=False)
                            fichiers = gr.File(label="Télécharger MP3, WAV, SRT et rapport",
                                               file_count="multiple")
                        btn_diagnostic.click(
                            fn=diagnostiquer,
                            inputs=[audio, texte, debut, vitesse],
                            outputs=[diagnostic],
                        )
                        btn_previsualisation.click(
                            fn=previsualiser_reference,
                            inputs=[audio, debut],
                            outputs=[resultat, previsualisation, diagnostic],
                            concurrency_limit=1,
                        )
                        btn_generer.click(
                            fn=generer,
                            inputs=[audio, texte, debut, vitesse, consentement, voix_preferentielle, style_personnel],
                            outputs=[resultat, ecoute, fichiers, diagnostic],
                            concurrency_limit=1,
                        )
                        gr.Markdown(
                            "📌 **Conseil :** privilégiez dix secondes de parole claire sans "
                            "musique. Si la génération échoue sur un ordinateur sans GPU, "
                            "essayez une phrase plus courte. Les résultats sont conservés dans "
                            "le dossier local `sorties-video-local/`."
                        )
                    with gr.Tab("LTX 2.5", id="ltx"):
                        from ltx_studio import panel
                        gr.Markdown(tableau.statut("LTX_API_KEY"))
                        panel(gr)
                    with gr.Tab("PixVerse", id="pix"):
                        tableau.panneau_pix(gr)
                    with gr.Tab("Podcast", id="pod"):
                        tableau.panneau_podcast(gr)
                    import ateliers
                    reload_list, filters, fields = ateliers.installer(gr, tabs)
                    library_button.then(reload_list, filters, fields, api_visibility="private")
                    import panneau_hybride
                    panneau_hybride.installer(gr)
                    import panneau_comfy
                    panneau_comfy.installer(gr)
                    import panneau_transcription
                    panneau_transcription.installer(gr)
                    import panneau_multipiste
                    panneau_multipiste.installer(gr)
                    import panneau_retouches
                    panneau_retouches.installer(gr)
                    import panneau_missions
                    panneau_missions.installer(gr)
                    import panneau_creatif
                    panneau_creatif.installer(gr)
                    import panneau_heritage_voix
                    panneau_heritage_voix.installer(gr)
                    import panneau_voix_eleves
                    panneau_voix_eleves.installer(gr)
                    import panneau_dialogues
                    panneau_dialogues.installer(gr)
                    import panneau_cinema
                    panneau_cinema.installer(gr)
                    import panneau_file_missions
                    panneau_file_missions.installer(gr)
                    import panneau_collaboration
                    panneau_collaboration.installer(gr)
                    import panneau_equipes
                    panneau_equipes.installer(gr)
                    import panneau_pool
                    panneau_pool.installer(gr)
                    import panneau_mobile
                    panneau_mobile.installer(gr)
                    import panneau_gratuit
                    panneau_gratuit.installer(gr)
                    import panneau_danse
                    panneau_danse.installer(gr)
                    import panneau_assistant_moteurs
                    panneau_assistant_moteurs.installer(gr)
                    import panneau_montage_musical
                    panneau_montage_musical.installer(gr)
                    import panneau_voix_afrique
                    panneau_voix_afrique.installer(gr)
                    import panneau_conseil_qualite
                    panneau_conseil_qualite.installer(gr)
                    import panneau_recette
                    panneau_recette.installer(gr)
                    import panneau_pedagogique
                    panneau_pedagogique.installer(gr)
                    import panneau_scenarisation_pedagogique
                    panneau_scenarisation_pedagogique.installer(gr)
                    import panneau_capsule_pedagogique
                    panneau_capsule_pedagogique.installer(gr)
                    import panneau_classe_apprenant
                    panneau_classe_apprenant.installer(gr)
                    import panneau_activites_export
                    panneau_activites_export.installer(gr)
                    import panneau_conformite_pedagogique
                    panneau_conformite_pedagogique.installer(gr)
                    import panneau_dossier_pedagogique
                    panneau_dossier_pedagogique.installer(gr)
                    import panneau_directeur_pedagogique
                    panneau_directeur_pedagogique.installer(gr)
                    import panneau_fp_prive
                    panneau_fp_prive.installer(gr)
            nav.connect(gr,tabs,controls).then(reload_list,filters,fields,api_visibility="private")
    return demo


def main() -> None:
    os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    import projets_montage
    projets_montage.assets().mkdir(parents=True, exist_ok=True)
    exchanges = projets_montage.root() / "echanges"
    exchanges.mkdir(parents=True, exist_ok=True)
    app = creer_interface()
    # Ne jamais changer l'hôte pour 0.0.0.0 ni activer share=True :
    # cela exposerait des échantillons sensibles sur le réseau.
    couleurs = (SCRIPTS / "studio.css").read_text(encoding="utf8")
    import protection_studio as protection
    managed=(SCRIPTS.parent/".installation-eboule.json").exists()
    protected=managed or protection.location().exists()
    if protected and not protection.location().is_file():
        raise RuntimeError("Protection locale absente. Réparation de l’installation requise.")
    port=int(os.environ.get("EBOULE_STUDIO_PORT","7860")) if managed else 7860
    if not 1024<=port<=65535:raise ValueError("Port local invalide.")
    app.launch(
        auth=protection.authenticate if protected else None,
        auth_message="Accès personnel — identifiant studio et votre mot de passe." if protected else None,
        css=couleurs,
        server_name="127.0.0.1", server_port=port,
        inbrowser=not managed, share=False,
        allowed_paths=[str(OUTPUT.resolve()), str(projets_montage.assets().resolve()), str(exchanges.resolve())],
        show_error=True,
    )


if __name__ == "__main__":
    main()
