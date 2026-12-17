"""Pilote de dialogue automatique avec casting local DEEG."""
import dialogues_heritage as d
import casting_heritage as cast
import planificateur_ia as p

def installer(gr):
    with gr.Tab("Dialogues IA",id="dialogues-ia"):
        gr.Markdown("### Dialogue illustré automatique\nChoisissez 2 à 4 voix importées, puis autant de portraits dans le même ordre. "
                    "Le scénariste écrit les répliques, les voix sont synthétisées localement et le monteur crée la vidéo et les SRT. "
                    "Ce pilote ne réalise pas de mouvements labiaux.")
        model=gr.Dropdown([],label="Scénariste Ollama")
        voices=gr.Dropdown(cast.choices(),multiselect=True,label="Casting vocal (ordre des personnages)")
        refresh=gr.Button("Détecter les voix et les modèles")
        images=gr.File(label="Portraits, dans l'ordre des voix",file_count="multiple",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        brief=gr.Textbox(label="Mission de dialogue",lines=4,max_length=2000)
        consent=gr.Checkbox(value=False,label="Je dispose des droits sur les portraits et les voix.")
        launch=gr.Button("Réaliser le dialogue",variant="primary")
        video=gr.Video(label="Vidéo à valider",interactive=False)
        audio=gr.File(label="Piste dialogue",interactive=False)
        captions=gr.File(label="SRT",interactive=False)
        report=gr.JSON(label="Rapport")
        def detect():
            try:
                names=p.models()
            except (ValueError,OSError,KeyError,TypeError):
                names=[]
            return gr.update(choices=names),gr.update(choices=cast.choices())
        def run(*args):
            try:
                r=d.execute(*args)
                return r["video"],r["audio"],r["srt"],r
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        refresh.click(detect,outputs=[model,voices],api_visibility="private")
        launch.click(run,[brief,model,voices,images,consent],[video,audio,captions,report],
                     api_visibility="private",concurrency_limit=1,trigger_mode="once")
