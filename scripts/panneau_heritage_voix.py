"""Atelier de reprise des profils vocaux DEEG."""
import heritage_voix as h
import casting_heritage as cast

def installer(gr):
    with gr.Tab("Voix DEEG",id="heritage-voices"):
        gr.Markdown("### Catalogue historique\nLes voix privées restent locales. Le catalogue ancien est conservé ; seules les références importées et autorisées sont proposées pour la synthèse Chatterbox. Les autres présélections historiques restent dans leur atelier d'origine.")
        table=gr.JSON(value=h.catalogue,label="Catalogue et disponibilité")
        key=gr.Dropdown([(x["name"],k) for k,x in h.PRIVATE.items()],label="Profil historique")
        source=gr.File(label="Référence originale",file_types=[".wav",".mp3",".m4a",".mp4",".webm",".flac",".ogg"],type="filepath")
        rights=gr.Textbox(label="Provenance et autorisation d'utilisation")
        sha=gr.Textbox(label="SHA-256 de l'original (si connu)")
        consent=gr.Checkbox(value=False,label="Je dispose du droit de réutiliser et reproduire cette voix.")
        add=gr.Button("Importer sans écrasement",variant="primary")
        refresh=gr.Button("Actualiser le catalogue")
        status=gr.Textbox(label="État",interactive=False)
        voice=gr.Dropdown(cast.choices(),label="Voix privée disponible")
        words=gr.Textbox(value="Bienvenue dans Éboulé Studio. Ensemble, construisons une école plus équitable.",label="Texte d'essai",lines=3)
        ok=gr.Checkbox(value=False,label="J'autorise cet essai vocal local.")
        listen=gr.Button("Générer un essai")
        audio=gr.Audio(label="Écouter la voix",interactive=False)
        def import_voice(k,path,rights,consent,sha):
            try:
                message=h.import_reference(k,path,rights,consent,sha)
                return message,h.catalogue(),gr.update(choices=cast.choices()),False
            except (ValueError,OSError,TypeError,KeyError) as exc:
                raise gr.Error(str(exc)) from None
        def preview(k,text,consent):
            try:
                return cast.speak(k,text,consent)
            except Exception as exc:
                raise gr.Error("Synthèse locale non terminée : "+type(exc).__name__) from None
        add.click(import_voice,[key,source,rights,consent,sha],[status,table,voice,consent],api_visibility="private",concurrency_limit=1)
        refresh.click(lambda:(h.catalogue(),gr.update(choices=cast.choices())),outputs=[table,voice],api_visibility="private")
        listen.click(preview,[voice,words,ok],audio,api_visibility="private",concurrency_limit=1)
