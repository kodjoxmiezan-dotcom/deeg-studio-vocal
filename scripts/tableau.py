"""Tableau de bord local. Les appels externes exigent une action distincte."""
import asyncio
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from uuid import uuid4

import pixverse_studio as pix
import podcastfy_studio as pod

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sorties-video-local"
ACTIONS = "https://github.com/kodjoxmiezan-dotcom/deeg-studio-vocal/actions/workflows/"


def statut(key):
    return "Clé locale configurée" if os.getenv(key, "").strip() else "Simulation disponible · clé locale absente"


def accueil(gr, tabs):
    gr.HTML('<div class="intro"><h2>Que souhaitez-vous créer ?</h2>'
            '<p>Choisissez un atelier pour commencer. Vos réglages restent en place quand vous changez d’onglet.</p></div>')
    cards = [
        ("edit", "Montage vidéo", "Assemblez vos images, votre narration, votre musique et vos sous-titres.", "Export MP4 · Paysage, portrait ou carré"),
        ("voix", "Narration", "Donnez une voix à votre texte avec un extrait de référence.", "Audio local · MP3, WAV et SRT"),
        ("ltx", "Vidéo LTX 2.5", "Créez un plan avec son à partir d’un texte ou d’une image.", statut("LTX_API_KEY")),
        ("pix", "Vidéo PixVerse", "Préparez un plan sans son et estimez les crédits nécessaires.", statut("PIXVERSE_API_KEY")),
        ("pod", "Podcast", "Écrivez un dialogue et attribuez une voix à chaque personne.", "Deux voix · Edge TTS en ligne"),
        ("mus", "Musique", "Composez une mélodie pour accompagner vos créations.", "Instrumental local · WAV"),
        ("img", "Images", "Illustrez un sujet ou créez une affiche avec titre.", "SD-Turbo et affiches · PNG"),
        ("ava", "Avatar", "Animez un personnage dessiné avec votre voix.", "Animation sonore · MP4"),
        ("lib", "Mes créations", "Retrouvez vos fichiers et réutilisez un son dans Avatar.", "Bibliothèque locale"),
    ]
    library_button = None

    def navigate(key):
        def select():
            return gr.Tabs(selected=key)
        return select

    for pair in ([cards[0]], cards[1:3], cards[3:5], cards[5:7], cards[7:9]):
        with gr.Row():
            for key, label, detail, state in pair:
                with gr.Column(elem_classes=["atelier", key], min_width=260):
                    gr.HTML(f'<div class="fiche"><h3>{label}</h3><p>{detail}</p><small>{state}</small></div>')
                    event = gr.Button("Ouvrir " + label + "  →", size="sm").click(
                        navigate(key), outputs=tabs, queue=False, api_visibility="private")
                    if key == "lib":
                        library_button = event
    gr.Markdown("**Clés et confidentialité** · Les secrets GitHub restent sur GitHub. "
                "Les simulations locales ne transmettent rien aux fournisseurs. "
                "Réservez les exécutions du dépôt public aux contenus non confidentiels.")
    gr.Markdown("**GitHub Actions** · " + " · ".join(
        f"[{label}]({ACTIONS}{file}.yml)" for label, file in
        [("Voix", "generer-voix"), ("LTX", "ltx-video"), ("PixVerse", "pixverse-video"),
         ("Podcastfy", "podcastfy-studio")]))

    return library_button


def traiter_pix(operation, prompt, image, seconds, quality, ratio, budget, consent, vid):
    if operation == "generation" and not consent:
        return "Confirmez l’utilisation de crédits avant l’envoi.", "", False
    if operation != "statut" and not prompt.strip():
        return "Décrivez la scène.", "", False
    try:
        data = pix.executer({
            "PIXVERSE_OPERATION": operation, "PIXVERSE_PROMPT": prompt,
            "PIXVERSE_MODE": "image" if image.strip() else "texte",
            "PIXVERSE_IMG_ID": image, "PIXVERSE_DUREE": str(int(seconds)),
            "PIXVERSE_QUALITE": quality, "PIXVERSE_RATIO": ratio,
            "PIXVERSE_AUTORISATION": str(consent), "PIXVERSE_CREDITS_MAX": str(int(budget or 0)),
            "PIXVERSE_API_KEY": os.getenv("PIXVERSE_API_KEY", "") if operation != "simulation" else "",
            "PIXVERSE_VIDEO_ID": vid, "PIXVERSE_PUBLIER_URL": "true",
        })
        msg = data.get("etat", "Statut PixVerse : " + str(data.get("statut")))
        if data.get("credits_estimes"):
            msg += f" Estimation : {data['credits_estimes']} crédits."
        if data.get("video_id"):
            msg += f" ID : {data['video_id']}."
        return msg, data.get("url", ""), False
    except (ValueError, RuntimeError) as exc:
        return str(exc), "", False
    except OSError:
        return "Vérifiez le rapport local et votre compte avant de réessayer.", "", False


def panneau_pix(gr):
    gr.Markdown("### PixVerse V6 · Vidéo sans son\n" + statut("PIXVERSE_API_KEY") +
                " · [Accéder à PixVerse](https://app.pixverse.ai)")
    prompt = gr.Textbox(label="Scène", lines=3, max_length=1500, placeholder="Décrivez le sujet, la lumière et le mouvement de caméra.")
    image = gr.Textbox(label="ID d’une image PixVerse (facultatif, le cadrage suit alors l’image)")
    with gr.Row():
        duration = gr.Radio(sorted(pix.DURATIONS), value=5, label="Durée en secondes")
        quality = gr.Radio(list(pix.RATES_V6_NO_AUDIO), value="360p", label="Qualité")
        ratio = gr.Dropdown(sorted(pix.RATIOS), value="16:9", label="Format du texte vers vidéo")
    preview = gr.Button("Estimer gratuitement", variant="primary")
    with gr.Accordion("Génération payante et suivi", open=False):
        gr.Markdown("Le budget contrôle l’estimation locale. PixVerse détermine le montant final.")
        limit = gr.Number(label="Budget indicatif en crédits", value=0, precision=0, minimum=0, maximum=500)
        agree = gr.Checkbox(label="J’autorise l’envoi de la scène et le débit de crédits PixVerse.", value=False)
        send = gr.Button("Générer avec mes crédits")
        vid = gr.Textbox(label="ID vidéo à consulter")
        check = gr.Button("Consulter le statut sans recréer la vidéo")
    state = gr.Textbox(label="Résultat", interactive=False)
    url = gr.Textbox(label="Lien vidéo privé fourni par PixVerse", interactive=False, buttons=["copy"])
    for button, operation in ((preview, "simulation"), (send, "generation"), (check, "statut")):
        def handler(op):
            def run(*args):
                return traiter_pix(op, *args)
            return run
        button.click(handler(operation), [prompt, image, duration, quality, ratio, limit, agree, vid],
                     [state, url, agree], api_visibility="private", concurrency_id="pixverse",
                     concurrency_limit=1, trigger_mode="once")


def examiner(text, a, b):
    try:
        pod.verifier_voix(a, b)
        lines = pod.lignes_dialogue(text)
        return f"{len(lines)} répliques · {sum(len(t.split()) for _, t in lines)} mots. Dialogue valide, aucun envoi."
    except ValueError as exc:
        return str(exc)


async def synthese(lines, a, b, folder):
    import edge_tts
    for i, (_, text) in enumerate(lines):
        await edge_tts.Communicate(text, (a, b)[i % 2]).save(str(folder / f"{i}.mp3"))


def produire_podcast(text, a, b, consent):
    if not consent:
        return "Autorisez l’envoi du dialogue pour créer le son.", None, [], False
    try:
        pod.verifier_voix(a, b)
        lines = pod.lignes_dialogue(text)
        if not all(shutil.which(binary) for binary in ("ffmpeg", "ffprobe")):
            return "Installez FFmpeg et FFprobe avant la synthèse.", None, [], False
        folder = OUT / "podcasts" / uuid4().hex[:12]
        folder.mkdir(parents=True)
        audio, srt, script = (folder / n for n in ("podcast.mp3", "podcast.srt", "dialogue.txt"))
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            asyncio.run(synthese(lines, a, b, temp))
            (temp / "clips.txt").write_text("".join(f"file '{i}.mp3'\n" for i in range(len(lines))), encoding="utf8")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-i", "clips.txt",
                            "-c:a", "libmp3lame", str(audio)], cwd=temp, check=True, timeout=180)
        duration = pod.duree_audio(audio)
        pod.sous_titres(lines, duration, srt)
        script.write_text(pod.dialogue_lisible(lines), encoding="utf8")
        return f"Podcast de {duration:.1f} s · minutage des sous-titres estimé.", str(audio), list(map(str, [audio, srt, script])), False
    except ValueError as exc:
        return str(exc), None, [], False
    except ImportError:
        return "Installez edge-tts depuis requirements-interface.txt.", None, [], False
    except Exception:
        return "Synthèse interrompue. Vérifiez Edge TTS, la connexion et FFmpeg.", None, [], False


def panneau_podcast(gr):
    gr.Markdown("### Dialogue à deux voix\nAlternez **ANIMATRICE** et **EXPERT** sur des lignes séparées. "
                "Le contrôle du texte fonctionne hors ligne.")
    text = gr.Textbox(label="Dialogue", lines=6, max_length=10000,
                      value=pod.EXEMPLE.read_text(encoding="utf8"))
    with gr.Row():
        a = gr.Dropdown(sorted(pod.VOIX_FR), value="fr-FR-DeniseNeural", label="Voix de l’animatrice")
        b = gr.Dropdown(sorted(pod.VOIX_FR), value="fr-FR-HenriNeural", label="Voix de l’expert")
    consent = gr.Checkbox(label="J’autorise l’envoi du dialogue à Microsoft Edge TTS pour la synthèse.", value=False)
    with gr.Row():
        review = gr.Button("Vérifier le dialogue")
        send = gr.Button("Créer le podcast", variant="primary")
    status = gr.Textbox(label="Résultat", interactive=False)
    audio = gr.Audio(label="Écouter", interactive=False)
    files = gr.File(label="MP3, sous-titres et dialogue", file_count="multiple", interactive=False)
    review.click(examiner, [text, a, b], status)
    send.click(produire_podcast, [text, a, b, consent], [status, audio, files, consent],
               api_visibility="private", concurrency_limit=1, trigger_mode="once")
