"""Atelier de montage local dans le tableau de bord Gradio."""
from pathlib import Path
import json
import creation as c
import montage as m


def sources():
    return c.catalogue("Images"), c.catalogue("Audio"), c.catalogue("Documents", ".srt")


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
        gr.Markdown("### Montage vidéo · MP4\nAssemblez vos images et vos sons sur cet ordinateur. "
                    "Les fichiers importés prennent la priorité sur les pistes de la bibliothèque.")
        images, audio, srt = sources()
        with gr.Row():
            refresh = gr.Button("Actualiser la bibliothèque", size="sm")
            demo = gr.Button("Charger l’exemple de la lagune", size="sm",
                             visible=example_file.is_file())
        gr.Markdown("#### 1 · Séquence d’images")
        with gr.Row():
            photos = gr.Dropdown(images, multiselect=True, label="Images de Mes créations", interactive=True)
            uploads = gr.File(file_count="multiple", file_types=[".png",".jpg",".jpeg",".webp"],
                              label="Ajouter des images après la sélection")
        gallery = gr.Gallery(label="Images disponibles · numéros des plans", columns=5, rows=1,
                             height=160, object_fit="contain", interactive=False)
        with gr.Row():
            order = gr.Textbox(label="Ordre des images", placeholder="Ex. 2 1 3 2", info="Vide = ordre affiché. Répétitions possibles.")
            lengths = gr.Textbox(label="Durées par plan en secondes", placeholder="Ex. 3 4,5 6 3",
                                 info="Vide = répartition automatique sur la narration.")
        with gr.Row():
            default = gr.Slider(1,30,value=4,step=1,label="Secondes par image sans narration ni durées")
            ratio = gr.Radio(list(m.FORMATS),value=next(iter(m.FORMATS)),label="Format de sortie")
        gr.Markdown("#### 2 · Son et sous-titres")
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
            return (*update(names,a,b,t),None,None,None,None,"","3,4 9,32",4,"Paysage 16:9",100,18)

        def thumbnails(names, files):
            return [(path, f"{i} · {Path(path).name}") for i,path in enumerate(listing(names,files),1)]

        def generate(names, a, b, s, files, v, music_file, subtitles, sequence, times, secs, fmt, g1, g2):
            try:
                path, info = m.export(listing(names,files),v or local(a),music_file or local(b),
                                      subtitles or local(s),sequence,times,secs,fmt,g1,g2)
                return info, path, path
            except (ValueError, OSError, OverflowError) as exc:
                return f"Montage interrompu. {exc}", None, None

        picks = [photos,voice,music,sub]
        fields = [*picks,uploads,speech,score,captions,order,lengths,default,ratio,vg,mg]
        for event in (refresh.click,tab.select):
            event(update,picks,picks,api_visibility="private")
        for event in (photos.change,uploads.change):
            event(thumbnails,[photos,uploads],gallery,api_visibility="private")
        demo.click(example,outputs=fields,api_visibility="private")
        render.click(generate,fields,[status,movie,download],concurrency_limit=1,
                     trigger_mode="once",api_visibility="private")
