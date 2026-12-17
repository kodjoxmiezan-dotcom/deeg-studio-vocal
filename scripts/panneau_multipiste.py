"""Atelier multipiste et export de timeline."""
import json
import creation as c
import multipiste as m


def installer(gr):
    with gr.Tab("Multipiste",id="multi"):
        gr.Markdown("### Composition multipiste\nUtilisez un MP4 du montage principal comme fond, puis ajoutez des images, vidéos et sons indépendants. Les vidéos superposées sont muettes ; importez leur son sur une piste audio si nécessaire.")
        state=gr.State([])
        title=gr.Textbox(value="Mon film",label="Titre")
        base=gr.File(label="Vidéo principale",file_types=[".mp4",".mov",".mkv",".webm"],type="filepath")
        library=gr.Dropdown(c.catalogue("Vidéos"),label="Ou vidéo de Mes créations")
        quality=gr.Radio(list(m.SIZES),value="1080p",label="Résolution paysage")
        refresh=gr.Button("Actualiser la bibliothèque")
        with gr.Row():
            kind=gr.Radio(list(m.KINDS),value="Vidéo / image",label="Type de piste")
            media=gr.File(label="Média à superposer",file_types=sorted(set.union(*m.KINDS.values())),type="filepath")
        with gr.Row():
            start=gr.Number(value=0,minimum=0,label="Début (s)")
            length=gr.Number(value=2,minimum=.04,label="Durée (s)")
            x=gr.Slider(0,100,value=90,label="Position horizontale (%)")
            y=gr.Slider(0,100,value=90,label="Position verticale (%)")
            width=gr.Slider(5,100,value=30,label="Largeur (%)")
            gain=gr.Slider(0,150,value=50,label="Volume audio (%)")
        with gr.Row():
            add=gr.Button("Ajouter la piste")
            remove=gr.Button("Retirer la dernière piste")
        tracks=gr.JSON(label="Pistes et minutage")
        with gr.Row():
            save=gr.Button("Enregistrer la composition")
            render=gr.Button("Exporter MP4",variant="primary")
            otio=gr.Button("Exporter OpenTimelineIO")
        versions=gr.Dropdown(m.versions(),label="Compositions enregistrées")
        reopen=gr.Button("Ouvrir la composition enregistrée")
        result=gr.File(label="Résultat",interactive=False)
        status=gr.Textbox(label="État",interactive=False)
        restored=gr.State(None)
        def add_row(rows,*row):
            if not row[1] or len(rows)>=12:
                raise gr.Error("Sélectionnez un média ; douze pistes maximum.")
            rows=[*rows,list(row)]
            return rows,[dict(type=r[0],nom=__import__("pathlib").Path(r[1]).name,debut=r[2],duree=r[3],x=r[4],y=r[5],largeur=r[6],volume=r[7]) for r in rows]
        def remove_row(rows):
            rows=rows[:-1]
            return rows,[dict(type=r[0],nom=__import__("pathlib").Path(r[1]).name,debut=r[2],duree=r[3],x=r[4],y=r[5],largeur=r[6],volume=r[7]) for r in rows]
        def operation(op):
            def run(path,name,rows,title,quality,old):
                try:
                    data=m.make(path or c.retrouver(name) or old,rows,title,quality)
                    if op=="save":
                        key=m.save(data)
                        return None,"Composition enregistrée.",gr.update(choices=m.versions(),value=key)
                    out=m.render(data) if op=="render" else m.export_otio(data)
                    return out,"Export terminé.",gr.update(choices=m.versions())
                except (OSError,ValueError,ImportError,KeyError,TypeError) as exc:
                    return None,str(exc),gr.update(choices=m.versions())
            return run
        def open_version(key):
            try:
                data=m.load(key)
                path=m.pm.resolve_asset(data["base"])
                rows=[[t["kind"],m.pm.resolve_asset(t["asset"]),t["start"],t["length"],t["x"],t["y"],t["width"],t["gain"]] for t in data["tracks"]]
                return None,None,path,rows,data["tracks"],data["title"],data["quality"],"Composition restaurée. Sélectionnez un autre fond pour le remplacer."
            except (OSError,ValueError,KeyError,TypeError) as exc:
                raise gr.Error(str(exc)) from None
        add.click(add_row,[state,kind,media,start,length,x,y,width,gain],[state,tracks],api_visibility="private")
        remove.click(remove_row,state,[state,tracks],api_visibility="private")
        refresh.click(lambda:gr.update(choices=c.catalogue("Vidéos")),outputs=library,api_visibility="private")
        fields=[base,library,state,title,quality,restored]
        for btn,op in [(save,"save"),(render,"render"),(otio,"otio")]:
            btn.click(operation(op),fields,[result,status,versions],api_visibility="private",concurrency_id="multipiste",concurrency_limit=1,trigger_mode="once")
        reopen.click(open_version,versions,[base,library,restored,state,tracks,title,quality,status],api_visibility="private")
