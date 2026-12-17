"""Atelier de montage local dans le tableau de bord Gradio."""
from pathlib import Path
import json
import creation as c
import montage as m
import regie

HERE = Path(__file__).resolve().parent


def sources():
    return c.catalogue("Images")+c.catalogue("Vidéos"), c.catalogue("Audio"), c.catalogue("Documents", ".srt")


def local(name):
    if not name:
        return None
    item = c.retrouver(name)
    if not item:
        raise ValueError("Un fichier est introuvable. Actualisez la bibliothèque.")
    return item


def listing(names, files):
    return [local(n) for n in names or []] + list(files or [])


def installer(gr):
    example_file = c.OUT / "demo-lagune" / "sources.demo"
    with gr.Tab("Montage", id="edit") as tab:
        gr.Markdown("### Montage vidéo · MP4\nAssemblez vos images, vos clips et vos sons sur cet ordinateur. "
                    "Les fichiers importés prennent la priorité sur les pistes de la bibliothèque.")
        images, audio, srt = sources()
        with gr.Row():
            refresh = gr.Button("Actualiser la bibliothèque", size="sm")
            demo = gr.Button("Charger l’exemple de la lagune", size="sm",
                             visible=example_file.is_file())
        gr.Markdown("#### 1 · Images et clips")
        with gr.Row():
            photos = gr.Dropdown(images, multiselect=True, label="Images et vidéos de Mes créations", interactive=True)
            uploads = gr.File(file_count="multiple", file_types=[".png",".jpg",".jpeg",".webp", *sorted(regie.CLIPS)],
                              label="Importer des images ou des vidéos")
        with gr.Row():
            default = gr.Slider(1,30,value=4,step=1,label="Durée des nouvelles images (s)")
            ratio = gr.Radio(list(m.FORMATS),value=next(iter(m.FORMATS)),label="Format de sortie")
        track = gr.HTML(value="", html_template='<div class="frise"></div>',
                        js_on_load=(HERE/"frise.js").read_text(encoding="utf8"),
                        css_template=(HERE/"frise.css").read_text(encoding="utf8"),
                        apply_default_css=False, elem_id="timeline-eboule")
        gr.Markdown("#### 2 · Son et sous-titres")
        clip_gain = gr.Slider(0,150,value=100,step=1,label="Son original des clips (%)")
        with gr.Row():
            with gr.Column(min_width=210):
                voice = gr.Dropdown(audio, label="Narration locale", interactive=True)
                speech = gr.File(label="Importer la narration", file_types=[".wav",".mp3",".m4a",".aac",".flac"])
                vg = gr.Slider(0,150,value=100,step=1,label="Voix (%)")
            with gr.Column(min_width=210):
                music = gr.Dropdown(audio,label="Musique locale", interactive=True)
                score = gr.File(label="Importer la musique", file_types=[".wav",".mp3",".m4a",".aac",".flac"])
                mg = gr.Slider(0,100,value=18,step=1,label="Musique (%)")
            with gr.Column(min_width=210):
                sub = gr.Dropdown(srt,label="Sous-titres locaux",interactive=True)
                captions = gr.File(label="Importer un SRT à incruster",file_types=[".srt"])
        gr.Markdown("Les pistes sont facultatives. La musique se répète et finit en fondu. "
                    "La dernière image reste visible jusqu’à la fin de la voix et des sous-titres.")
        render = gr.Button("Exporter en MP4", variant="primary")
        status = gr.Textbox(label="État du montage", interactive=False)
        with gr.Row():
            movie = gr.Video(label="Aperçu du montage",interactive=False)
            download = gr.File(label="Télécharger le MP4", interactive=False)

        def update(names, a, b, s):
            pics, sound, titles = sources()
            return (gr.update(choices=pics, value=[n for n in names or [] if n in pics]),
                    gr.update(choices=sound,value=a if a in sound else None),
                    gr.update(choices=sound,value=b if b in sound else None),
                    gr.update(choices=titles,value=s if s in titles else None))

        def example():
            names, a, b, t = json.loads(example_file.read_text(encoding="utf8"))
            if not set([*names,a,b,t]).issubset(c.catalogue()):
                raise gr.Error("Il manque un fichier de démonstration.")
            return (*update(names,a,b,t),None,None,None,None,
                    regie.sync(listing(names,None),4,example=True),4,"Paysage 16:9",100,18,0)

        def synchronize(names,files,secs,raw):
            try:
                return regie.sync(listing(names,files),secs,raw)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from None

        def generate(names, a, b, s, files, v, music_file, subtitles, raw, secs, fmt, g1, g2, g3):
            try:
                if not raw:
                    raise ValueError("Ajoutez vos médias à la timeline.")
                path, info = m.export(listing(names,files),v or local(a),music_file or local(b),
                                      subtitles or local(s),default=secs,ratio=fmt,voice_gain=g1,
                                      music_gain=g2,frise=raw,clip_gain=g3)
                return info, path, path
            except (ValueError, OSError, OverflowError, KeyError, TypeError) as exc:
                return f"Montage interrompu. {exc}", None, None

        picks = [photos,voice,music,sub]
        fields = [*picks,uploads,speech,score,captions,track,default,ratio,vg,mg,clip_gain]
        for event in (refresh.click,tab.select):
            event(update,picks,picks,api_visibility="private")
        gr.on(triggers=[photos.change,uploads.change],fn=synchronize,
              inputs=[photos,uploads,default,track],outputs=track,api_visibility="private",
              trigger_mode="always_last",concurrency_id="frise",concurrency_limit=1)
        demo.click(example,outputs=fields,api_visibility="private")
        render.click(generate,fields,[status,movie,download],concurrency_limit=1,
                     trigger_mode="once",api_visibility="private")
