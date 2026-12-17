"""Atelier de montage local dans le tableau de bord Gradio."""
from pathlib import Path
import json
import creation as c
import montage as m
import regie
import projets_montage as pm
import partage_projets as partage
from zipfile import BadZipFile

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
        gr.Markdown("#### Projets modifiables · sauvegardes locales")
        restored = gr.State({})
        with gr.Row():
            title = gr.Textbox(label="Nom du projet", value="Mon montage")
            revisions = gr.Dropdown(pm.versions(), label="Versions enregistrées", interactive=True)
        with gr.Row():
            save_button = gr.Button("Enregistrer une version", variant="primary")
            open_button = gr.Button("Ouvrir la version choisie")
            new_button = gr.Button("Nouveau projet")
            refresh_versions = gr.Button("Actualiser les projets", size="sm")
        project_status = gr.Textbox(label="État du projet", interactive=False)
        with gr.Accordion("Échanger un projet modifiable (ZIP)", open=False):
            gr.Markdown("Choisissez une version enregistrée. L’archive contient les médias originaux ; partagez-la uniquement avec des personnes autorisées.")
            bundle_export=gr.Button("Exporter la version choisie en ZIP")
            bundle_file=gr.File(label="Projet portable",interactive=False)
            bundle_input=gr.File(label="Importer un projet de confiance",file_types=[".zip"],type="filepath")
            bundle_consent=gr.Checkbox(value=False,label="Je fais confiance à la provenance du projet et de ses médias.")
            bundle_import=gr.Button("Importer comme nouvelle copie")
        gr.Markdown("#### 1 · Images et clips")
        with gr.Row():
            photos = gr.Dropdown(images, multiselect=True, label="Images et vidéos de Mes créations", interactive=True)
            uploads = gr.File(file_count="multiple", file_types=[".png",".jpg",".jpeg",".webp", *sorted(regie.CLIPS)],
                              label="Importer des images ou des vidéos")
        with gr.Row():
            default = gr.Slider(1,30,value=4,step=1,label="Durée des nouvelles images (s)")
            ratio = gr.Radio(list(m.FORMATS),value=next(iter(m.FORMATS)),label="Format de sortie")
        track = gr.HTML(value="", html_template='<div class="frise"></div><div class="montage-preview"></div>',
                        js_on_load=(HERE/"frise.js").read_text(encoding="utf8") + "\n" +
                                   (HERE/"previsualisation_montage.js").read_text(encoding="utf8"),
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
        with gr.Row():
            keep_v = gr.Checkbox(value=True, label="Conserver la narration restaurée")
            keep_m = gr.Checkbox(value=True, label="Conserver la musique restaurée")
            keep_s = gr.Checkbox(value=True, label="Conserver le SRT restauré")
        gr.Markdown("Les pistes sont facultatives. La musique se répète et finit en fondu. "
                    "La dernière image reste visible jusqu’à la fin de la voix et des sous-titres.")
        encoder = gr.Radio(["CPU", "Automatique GPU"], value="CPU",
                           label="Encodage MP4 (le GPU accélère la compression, pas tous les effets)")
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

        def collect(names, a, b, s, files, v, music_file, subtitles, raw, secs, fmt,
                    g1, g2, g3, state, kv, km, ks):
            state = state or {}
            paths = list(dict.fromkeys([*state.get("paths", []), *listing(names, files)]))
            old = state.get("audio", {})
            tracks = [v or local(a) or (old.get("voice") if kv else None),
                      music_file or local(b) or (old.get("music") if km else None),
                      subtitles or local(s) or (old.get("srt") if ks else None)]
            settings = dict(default=secs, ratio=fmt, vg=g1, mg=g2, cg=g3)
            return paths, tracks, settings

        def synchronize(*values):
            try:
                paths, tracks, settings = collect(*values)
                raw = regie.sync(paths, settings["default"], values[8])
                return pm.preview(raw, paths, *tracks, settings)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                raise gr.Error(str(exc)) from None

        def generate(*values):
            encoding_mode, values = values[-1], values[:-1]
            try:
                paths, tracks, settings = collect(*values)
                raw = values[8]
                if not raw:
                    raise ValueError("Ajoutez vos médias à la timeline.")
                path, info = m.export(paths, *tracks, default=settings["default"],
                                      ratio=settings["ratio"], voice_gain=settings["vg"],
                                      music_gain=settings["mg"], frise=raw, clip_gain=settings["cg"],
                                      encoding_mode=encoding_mode)
                return info, path, path
            except (ValueError, OSError, OverflowError, KeyError, TypeError) as exc:
                return f"Montage interrompu. {exc}", None, None

        def save_project(name, *values):
            try:
                paths, tracks, settings = collect(*values)
                state = dict(values[14] or {})
                key = pm.save(name, state.get("project"), paths, *tracks, values[8], settings)
                state["project"] = key.split("/")[0]
                return state, gr.update(choices=pm.versions(), value=key), "Version enregistrée sur cet ordinateur."
            except (ValueError, OSError, KeyError, TypeError) as exc:
                raise gr.Error(str(exc)) from None

        def open_project(key):
            try:
                x, paths, audio, raw = pm.load(key)
                cfg = x["settings"]
                state = dict(project=x["project"], paths=paths, audio=audio)
                raw = pm.preview(raw, paths, audio["voice"], audio["music"], audio["srt"], cfg)
                return ([], None, None, None, None, None, None, None,
                        raw, cfg["default"], cfg["ratio"], cfg["vg"], cfg["mg"], cfg["cg"],
                        state, True, True, True, x["title"],
                        "Version ouverte. Les pistes et les médias originaux sont restaurés.")
            except (ValueError, OSError, KeyError, TypeError) as exc:
                raise gr.Error(str(exc)) from None

        def new_project():
            return ([], None, None, None, None, None, None, None, "", 4,
                    "Paysage 16:9", 100, 18, 100, {}, True, True, True,
                    "Mon montage", "Nouveau projet. Les versions précédentes sont conservées.")

        def demo_project():
            return (*example(), {}, True, True, True)

        picks = [photos,voice,music,sub]
        fields = [*picks,uploads,speech,score,captions,track,default,ratio,vg,mg,clip_gain,
                  restored,keep_v,keep_m,keep_s]
        for event in (refresh.click,tab.select):
            event(update,picks,picks,api_visibility="private").then(
                synchronize, fields, track, api_visibility="private")
        triggers = [p.input for p in [photos,voice,music,sub,ratio,vg,mg,clip_gain,keep_v,keep_m,keep_s]]
        for f in (uploads,speech,score,captions):
            triggers.extend([f.upload,f.clear,f.delete])
        gr.on(triggers=triggers,fn=synchronize,inputs=fields,outputs=track,api_visibility="private",
              trigger_mode="always_last",concurrency_id="frise",concurrency_limit=1)
        demo.click(demo_project,outputs=fields,api_visibility="private").then(
            synchronize,fields,track,api_visibility="private")
        render.click(generate,[*fields,encoder],[status,movie,download],concurrency_limit=1,
                     trigger_mode="once",api_visibility="private")
        save_button.click(save_project,[title,*fields],[restored,revisions,project_status],
                          concurrency_limit=1,api_visibility="private")
        open_button.click(open_project,[revisions],[*fields,title,project_status],api_visibility="private")
        new_button.click(new_project,outputs=[*fields,title,project_status],api_visibility="private")
        def export_shared(key):
            try:
                return partage.export_bundle(key),"Archive prête à partager."
            except (OSError,ValueError,KeyError,TypeError) as exc:
                raise gr.Error(str(exc)) from None

        def import_shared(path,consent):
            if not consent:
                raise gr.Error("Confirmez la provenance du projet.")
            try:
                key=partage.import_bundle(path)
                return gr.update(choices=pm.versions(),value=key),"Copie importée. Cliquez sur Ouvrir la version choisie.",False
            except (OSError,ValueError,KeyError,TypeError,BadZipFile) as exc:
                raise gr.Error(str(exc)) from None

        bundle_export.click(export_shared,revisions,[bundle_file,project_status],api_visibility="private")
        bundle_import.click(import_shared,[bundle_input,bundle_consent],[revisions,project_status,bundle_consent],
                            api_visibility="private",concurrency_limit=1,trigger_mode="once")
        refresh_versions.click(lambda: gr.update(choices=pm.versions()),outputs=revisions,
                               api_visibility="private")
