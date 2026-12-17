"""Atelier de sous-titrage local."""
import transcription as t
import creation as c


def installer(gr):
    with gr.Tab("Sous-titres IA",id="asr"):
        gr.Markdown("### Transcrire et sous-titrer\n"
                    "Faster-Whisper fonctionne sur CPU ou CUDA NVIDIA selon les dépendances installées. "
                    "Aucun média n'est envoyé. Les modèles sont installés séparément.")
        source=gr.File(label="Audio ou vidéo locale",file_types=sorted(t.MEDIA),type="filepath")
        library=gr.Dropdown(c.catalogue("Audio")+c.catalogue("Vidéos"),label="Ou choisir dans Mes créations")
        refresh=gr.Button("Actualiser les fichiers et modèles")
        with gr.Row():
            model=gr.Dropdown(t.installed(),label="Modèle local")
            mode=gr.Radio(t.MODES,value="Automatique",label="Moteur")
            language=gr.Radio(list(t.LANGS),value="Français",label="Langue")
        go=gr.Button("Transcrire",variant="primary")
        status=gr.Textbox(label="État",interactive=False)
        result=gr.Textbox(label="SRT généré (à relire)",lines=10,interactive=False)
        srt=gr.File(label="Sous-titres SRT",interactive=False)
        txt=gr.File(label="Transcription TXT",interactive=False)
        def run(path,name,*args):
            try:
                info,s,tfile,raw=t.transcribe(path or c.retrouver(name),*args)
                return info,raw,s,tfile
            except (ValueError,OSError,RuntimeError,ImportError,TypeError) as exc:
                return str(exc),"",None,None
        refresh.click(lambda:(gr.update(choices=c.catalogue("Audio")+c.catalogue("Vidéos")),
                              gr.update(choices=t.installed())),outputs=[library,model],api_visibility="private")
        go.click(run,[source,library,model,mode,language],[status,result,srt,txt],
                 api_visibility="private",concurrency_limit=1,trigger_mode="once")
