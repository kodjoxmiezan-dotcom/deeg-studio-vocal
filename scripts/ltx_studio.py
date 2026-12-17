"""LTX 2.5 Fast — aucune requête avant confirmation."""
import json
import os
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "https://api.ltx.io/v2/"
DEST = Path(__file__).resolve().parents[1] / "sorties-video-local" / "ltx"
FORMATS = ["1280x720", "720x1280", "720x720"]


def plan(prompt, image="", duration=6, resolution=FORMATS[0], audio=True):
    prompt, image = prompt.strip(), image.strip()
    if not prompt or len(prompt) > 2000:
        raise ValueError("Décrivez votre scène en 1 à 2 000 caractères.")
    if resolution not in FORMATS or duration not in (6, 8, 10):
        raise ValueError("Format ou durée non pris en charge.")
    data = dict(model="ltx-2-5-fast", prompt=prompt, duration=int(duration),
                resolution=resolution, fps=24, generate_audio=bool(audio))
    if image:
        u = urlsplit(image)
        if u.scheme != "https" or not u.hostname or u.username or u.password:
            raise ValueError("Utilisez une adresse HTTPS publique pour votre image.")
        data["image_uri"] = image
    return ("image-to-video" if image else "text-to-video"), data


def api(route, key, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = Request(BASE + route, data=body, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        return json.load(response)


def execute(prompt, image="", duration=6, resolution=FORMATS[0], audio=True,
            confirmed=False):
    route, payload = plan(prompt, image, duration, resolution, audio)
    if not confirmed:
        return (f"Simulation gratuite • {route} • {resolution} • {duration} s. "
                f"Estimation si envoyé : {duration * 0.09:.2f} USD. Aucun envoi."), None
    key = os.getenv("LTX_API_KEY", "").strip()
    if not key:
        raise ValueError("Configurez LTX_API_KEY avant la génération.")
    job = ""
    try:
        ident = api(route, key, payload)["id"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,150}", ident):
            raise ValueError
        job = ident
        for _ in range(120):
            time.sleep(5)
            state = api(route + "/" + job, key)
            if state["status"] == "failed":
                raise RuntimeError("Échec chez LTX. Consultez la tâche " + job)
            if state["status"] == "completed":
                url = state["result"]["video_url"]
                if urlsplit(url).scheme != "https":
                    raise ValueError
                DEST.mkdir(parents=True, exist_ok=True)
                path = DEST / ("ltx-" + job + ".mp4")
                temp = path.with_suffix(".part")
                try:
                    with urlopen(url, timeout=120) as src, temp.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    with temp.open("rb") as stream:
                        if stream.read(8)[4:] != b"ftyp":
                            raise ValueError
                    temp.replace(path)
                finally:
                    temp.unlink(missing_ok=True)
                return "Vidéo enregistrée • " + job, str(path)
        raise RuntimeError("Délai dépassé. Vérifiez la tâche avant de relancer : " + job)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        code = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else "Réponse ou réseau indisponible"
        raise RuntimeError(f"{code}. Vérifiez la console LTX avant de relancer. {job}") from None


def panel(gr):
    gr.Markdown("### LTX 2.5 Fast · Vidéo et son\n"
                "[Ouvrir LTX Studio](https://app.ltx.studio) · "
                "[Console API](https://console.ltx.io/) · [Tarifs](https://docs.ltx.io/pricing)")
    prompt = gr.Textbox(label="Décrivez la scène, le mouvement et le son", lines=3,
                        placeholder="La caméra traverse une cour d’école au matin. Des oiseaux chantent.")
    image = gr.Textbox(label="Image de départ (URL HTTPS publique facultative)")
    with gr.Row():
        duration = gr.Radio([6, 8, 10], value=6, label="Durée en secondes")
        ratio = gr.Radio(FORMATS, value=FORMATS[0], label="Paysage, portrait ou carré")
        audio = gr.Checkbox(value=True, label="Générer le son")
    gr.Markdown("Estimation à 0,09 USD/s • 6 s = 0,54 USD · 8 s = 0,72 USD · 10 s = 0,90 USD")
    agree = gr.Checkbox(value=False, label="J’autorise l’envoi du texte et de l’URL à LTX et le débit des crédits API.")
    with gr.Row():
        preview = gr.Button("Simuler gratuitement")
        send = gr.Button("Générer avec mes crédits", variant="primary")
    status = gr.Textbox(label="État", interactive=False)
    result = gr.Video(label="Vidéo MP4", interactive=False)
    inputs = [prompt, image, duration, ratio, audio]

    def run(*args):
        try:
            return (*execute(*args), False)
        except (ValueError, RuntimeError) as exc:
            return str(exc), None, False

    def submit(*args):
        if not args[-1]:
            return "Confirmez le débit de crédits pour générer.", None, False
        return run(*args)

    preview.click(run, inputs, [status, result, agree], api_visibility="private")
    send.click(submit, inputs + [agree], [status, result, agree],
               concurrency_limit=1, api_visibility="private", trigger_mode="once")


if __name__ == "__main__":
    try:
        message, _ = execute(os.environ["PROMPT"], os.getenv("IMAGE", ""),
                             int(os.environ["DURATION"]), os.environ["FORMAT"],
                             confirmed=os.getenv("CONFIRM") == "true")
        print(message)
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from None
