import montage_musical as mm
import montage as m

def installer(gr):
    with gr.Tab("Montage musical",id="montage-musical"):
        gr.Markdown("### Monter un clip sur sa musique originale\nAnalyse locale des attaques sonores ou partition JSON exportée de Mondo (read_music_score). Fournissez des plans vidéo déjà produits et autorisés. Aucun plan fixe ni génération de substitution.")
        audio=gr.Audio(type="filepath",label="Musique originale (5 à 120 s)")
        score=gr.File(type="filepath",file_types=[".json"],label="Partition Mondo (facultative)")
        clips=gr.File(type="filepath",file_count="multiple",file_types=[".mp4",".mov",".webm",".mkv"],label="Plans dans l'ordre de montage")
        ratio=gr.Dropdown(list(m.FORMATS),value="Paysage 16:9",label="Format")
        ok=gr.Checkbox(value=False,label="Je dispose des droits sur la musique et les plans.")
        preview=gr.Button("Analyser les points de coupe")
        run=gr.Button("Assembler le clip",variant="primary")
        report=gr.JSON(label="Découpage et qualification technique")
        video=gr.Video(label="Clip final",interactive=False)
        file=gr.File(label="Rapport JSON",interactive=False)
        def analyze(a,c,s,consent):
            if not consent:raise gr.Error("Autorisation requise.")
            return mm.analyze(a,len(c or []),s)
        preview.click(analyze,[audio,clips,score,ok],report,api_visibility="private")
        run.click(mm.assemble,[audio,clips,score,ratio,ok],[video,report,file],api_visibility="private",concurrency_limit=1,trigger_mode="once")
