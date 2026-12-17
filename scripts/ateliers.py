"""Commandes Gradio des ateliers et bibliothèque."""
from pathlib import Path
import subprocess

import creation as c
import hybride


def installer(gr, tabs):
    def action(fn):
        def go(*args):
            try:
                return fn(*args)
            except ValueError as exc:
                raise gr.Error(str(exc)) from None
            except (subprocess.SubprocessError, OSError, ImportError, RuntimeError) as exc:
                raise gr.Error(f"Création interrompue ({type(exc).__name__}). Vérifiez les fichiers et les dépendances.") from None
        return go

    with gr.Tab("Musique", id="mus"):
        gr.Markdown("### Composer un instrumental\nSynthèse instrumentale locale. Changez le numéro de variation pour modifier la mélodie.")
        style = gr.Radio(c.STYLES, value=c.STYLES[0], label="Timbre")
        with gr.Row():
            tempo = gr.Slider(60,150,100,step=1,label="Tempo en battements par minute")
            bars = gr.Radio([4,8,16], value=8, label="Mesures à quatre temps")
            seed = gr.Number(value=1,precision=0,minimum=0,maximum=999999,label="Variation")
        play = gr.Button("Composer en WAV", variant="primary")
        track = gr.Audio(label="Écoute et téléchargement", interactive=False)
        play.click(action(c.composer), [style,tempo,bars,seed], track, api_visibility="private")

    with gr.Tab("Images", id="img"):
        gr.Markdown("### Illustration IA · SD-Turbo\nGénération locale CPU/GPU ou serveur privé, 512 × 512 pixels. "
                    "Décrivez le sujet, les couleurs et la lumière, de préférence en anglais. "
                    "[Fiche et licence du modèle](https://huggingface.co/stabilityai/sd-turbo)")
        prompt = gr.Textbox(label="Description de l’illustration", lines=2, max_length=500,
                            placeholder="A sunlit library beside a lagoon, gouache illustration, warm ochre and teal")
        seed = gr.Number(value=42, precision=0, minimum=0, maximum=999999, label="Variation")
        mode = gr.Radio(hybride.MODES, value=hybride.MODES[0], label="Moteur de calcul")
        consent = gr.Checkbox(value=False, label="Autoriser l’envoi du texte au serveur privé et les frais éventuels.")
        draw = gr.Button("Générer une illustration", variant="primary")
        with gr.Accordion("Créer une affiche avec titre, sans IA", open=True):
            title = gr.Textbox(label="Titre", max_length=80, value="Éboulé Studio")
            with gr.Row():
                colors = gr.Radio(list(c.PALETTES), value="Lagune", label="Palette")
                size = gr.Radio(["Carré","Portrait","Paysage"],value="Paysage",label="Format")
            poster = gr.Button("Créer l’affiche")
        result = gr.Image(label="Résultat PNG", interactive=False, format="png")
        draw.click(action(c.illustrer), [prompt,seed,mode,consent],result,concurrency_limit=1,api_visibility="private")
        poster.click(action(c.affiche), [title,colors,size],result,api_visibility="private")

    with gr.Tab("Avatar", id="ava"):
        gr.Markdown("### Faire parler un personnage\nImportez un enregistrement ou choisissez un fichier dans Mes créations. "
                    "La bouche du personnage suit le volume du son pendant les 60 premières secondes. "
                    "Rendu local, sans reconnaissance des phonèmes.")
        with gr.Row():
            with gr.Column():
                audio = gr.Audio(type="filepath", label="Voix à animer", sources=["upload","microphone"])
                palette = gr.Radio(list(c.PALETTES), value="Lagune", label="Décor")
                create = gr.Button("Créer la vidéo MP4", variant="primary")
            video = gr.Video(label="Avatar · 512 × 512", interactive=False)
        create.click(action(c.animer), [audio,palette],video,concurrency_limit=1,api_visibility="private")

    with gr.Tab("Mes créations", id="lib") as library:
        gr.Markdown("### Bibliothèque locale\nFichiers enregistrés sur cet ordinateur, du plus récent au plus ancien.")
        with gr.Row():
            kind = gr.Dropdown(["Tout",*c.TYPES],value="Tout",label="Type de fichier")
            query = gr.Textbox(label="Rechercher par nom",placeholder="Ex. podcast")
            refresh = gr.Button("Actualiser")
        choice = gr.Dropdown(choices=[],label="Créations",interactive=True)
        download = gr.File(label="Télécharger", interactive=False)
        use = gr.Button("Animer cet audio dans Avatar",visible=False)
        listen = gr.Audio(label="Écouter",interactive=False,visible=False)
        picture = gr.Image(label="Illustration",interactive=False,visible=False)
        watch = gr.Video(label="Regarder",interactive=False,visible=False)

        def preview(value):
            path = c.retrouver(value)
            ext = Path(path).suffix.lower() if path else ""
            updates = [gr.update(value=path if ext in c.TYPES[k] else None, visible=ext in c.TYPES[k])
                       for k in ("Audio","Images","Vidéos")]
            return path, gr.update(visible=ext in c.TYPES["Audio"]), *updates

        def reload_list(category, search):
            names = c.catalogue(category,search)
            name = names[0] if names else None
            return gr.update(choices=names,value=name,label=f"Créations ({len(names)})"), *preview(name)

        def transfer(name):
            path = c.retrouver(name)
            if not path or Path(path).suffix.lower() not in c.TYPES["Audio"]:
                raise gr.Error("Sélectionnez un fichier audio.")
            return path, gr.Tabs(selected="ava")

        outputs = [download,use,listen,picture,watch]
        for event in (library.select,refresh.click,kind.input,query.submit):
            event(reload_list,[kind,query],[choice,*outputs],api_visibility="private")
        choice.input(preview,choice,outputs,api_visibility="private")
        use.click(transfer,choice,[audio,tabs],api_visibility="private")
        return reload_list, [kind,query], [choice,*outputs]
