"""Outils d'amélioration audiovisuelle locale."""
import retouches_locales as r
import subprocess


def installer(gr):
    with gr.Tab("Retouches",id="retouches"):
        gr.Markdown("### Retouches locales\nLes modèles IA sont facultatifs et doivent être installés au préalable. Aucun téléchargement automatique.")
        source=gr.File(label="Image",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        with gr.Row():
            cut=gr.Button("Supprimer le fond (U2-Net)")
            scale=gr.Radio([2,4],value=2,label="Agrandissement")
            mode=gr.Radio(["Classique","Real-ESRGAN local"],value="Classique",label="Moteur")
            enlarge=gr.Button("Agrandir l'image")
        result=gr.Image(label="Résultat",interactive=False)
        gr.Markdown("### Séparer la voix et l'accompagnement\nPilote Demucs CPU, limité aux 10 premières minutes. Utilisez des enregistrements que vous êtes autorisé à traiter.")
        audio=gr.File(label="Audio",file_types=[".wav",".mp3",".flac",".m4a"],type="filepath")
        split=gr.Button("Séparer les pistes")
        files=gr.File(label="Voix et accompagnement WAV",file_count="multiple",interactive=False)
        def safe(fn):
            def run(*args):
                try:
                    return fn(*args)
                except (ValueError,OSError,ImportError,RuntimeError,subprocess.SubprocessError) as exc:
                    raise gr.Error(str(exc)) from None
            return run
        cut.click(safe(r.remove_background),source,result,api_visibility="private",concurrency_limit=1)
        enlarge.click(safe(r.upscale),[source,scale,mode],result,api_visibility="private",concurrency_limit=1)
        split.click(safe(r.separate),audio,files,api_visibility="private",concurrency_limit=1)
