"""Atelier local d'écoute et de réutilisation d'enregistrements d'élèves."""
import voix_eleves as v

def installer(gr):
    with gr.Tab("Voix d’élèves — enregistrements",id="voix-eleves"):
        gr.Markdown("### Enregistrements privés d’élèves\nImportez les fichiers reçus, écoutez et renommez-les. "
                    "Les originaux sont conservés hors Git. Aucune déduction de genre, aucun clonage, "
                    "aucune utilisation en synthèse IA. La réutilisation dans une production exige l’autorisation du représentant légal.")
        src=gr.File(label="Pack ZIP privé",file_types=[".zip"],type="filepath")
        status=gr.Textbox(label="État",interactive=False)
        inventory=gr.JSON(value=v.catalogue,label="Catalogue des enregistrements")
        key=gr.Dropdown(v.choices(),label="Choisir un enregistrement")
        name=gr.Textbox(label="Nom artistique (modifiable)")
        category=gr.Radio(list(v.CATEGORIES),value=v.CATEGORIES[0],label="Catégorie indiquée par vous")
        player=gr.Audio(label="Écouter l’enregistrement reçu",interactive=False)
        role=gr.Dropdown([v.UNASSIGNED],value=v.UNASSIGNED,label="Personnage du scénario")
        casting=gr.JSON(label="Répliques du personnage dans le scénario",visible=True)
        def update(message):
            return message,v.catalogue(),gr.update(choices=v.choices())
        def guard(fn):
            def wrapped(*args):
                try: return fn(*args)
                except (ValueError,OSError,TypeError,KeyError) as exc: raise gr.Error(str(exc)) from None
            return wrapped
        gr.Button("Importer le pack",variant="primary").click(guard(lambda p:update(v.import_pack(p))),src,[status,inventory,key],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
        gr.Button("Actualiser").click(lambda:(v.catalogue(),gr.update(choices=v.choices())),outputs=[inventory,key],api_visibility="private")
        gr.Markdown("### Séquences d’expression — passages et réactions")
        inventory_segments=gr.JSON(label="Séquences proposées (pauses acoustiques, à écouter et vérifier)")
        sid=gr.Dropdown(["NOUVELLE"],label="Séquence à écouter ou modifier")
        title=gr.Textbox(label="Titre de la séquence")
        typ=gr.Dropdown(list(v.SEGMENT_TYPES),value=v.SEGMENT_TYPES[0],label="Type de passage à valider à l'écoute")
        with gr.Row():
            start=gr.Number(value=0,minimum=0,precision=4,label="Début (s)")
            end=gr.Number(value=1,minimum=0,precision=4,label="Fin (s)")
        words=gr.Textbox(label="Paroles exactes, si présentes (facultatif)",lines=2)
        reply=gr.Dropdown([],label="Réplique correspondante (facultatif)")
        match=gr.Checkbox(value=False,label="J’ai vérifié que la séquence correspond exactement à la réplique sélectionnée.")
        clip=gr.Audio(label="Écouter le passage isolé",interactive=False)
        def show(k):
            r,a=v.read(k)
            return (r["nom"],r["categorie"],str(a),gr.update(choices=v.roles(k),value=r.get("personnage",v.UNASSIGNED)),
                    v.refs(k),v.segments(k),gr.update(choices=[("Nouvelle séquence","NOUVELLE"),*v.segment_choices(k)],value=None),
                    gr.update(choices=[(x["id"]+" — "+x["scene"],x["id"]) for x in v.refs(k)],value=None))
        gr.Button("Ouvrir le profil et écouter").click(guard(show),key,[name,category,player,role,casting,inventory_segments,sid,reply],api_visibility="private")
        def assign(k,r):
            message=v.assign(k,r)
            return message,v.catalogue(),v.refs(k),gr.update(choices=[(x["id"]+" — "+x["scene"],x["id"]) for x in v.refs(k)],value=None),False
        gr.Button("Associer le personnage").click(guard(assign),[key,role],[status,inventory,casting,reply,match],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
        def open_segment(k,i):
            if i=="NOUVELLE":
                return "",v.SEGMENT_TYPES[0],0.0,min(1.,v.read(k)[0]["mesures"]["duree_secondes"]),"",None,False,None
            s=v.segment(k,i)
            return s["titre"],s["categorie"],s["debut_s"],s["fin_s"],s["texte"],s["replique"] or None,False,v.preview_segment(k,i)
        gr.Button("Écouter la séquence sélectionnée").click(guard(open_segment),[key,sid],[title,typ,start,end,words,reply,match,clip],api_visibility="private")
        def save(k,i,t,c,a,b,w,r,m):
            message=v.save_segment(k,i,t,c,a,b,w,r,m)
            return message,v.segments(k),gr.update(choices=[("Nouvelle séquence","NOUVELLE"),*v.segment_choices(k)]),False
        gr.Button("Enregistrer le découpage et le titre").click(guard(save),[key,sid,title,typ,start,end,words,reply,match],[status,inventory_segments,sid,match],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
        gr.Button("Enregistrer le nom et la catégorie").click(guard(lambda k,n,c:update(v.rename(k,n,c))),[key,name,category],[status,inventory,key],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
        gr.Markdown("### Réutiliser le passage enregistré, sans transformer les paroles")
        proof=gr.Textbox(label="Référence de l’accord du représentant légal (sans données personnelles sensibles)",max_length=300)
        confirm=gr.Checkbox(value=False,label="Je confirme avoir obtenu l’accord du représentant légal pour réutiliser cet enregistrement dans le projet pédagogique.")
        gr.Button("Enregistrer l’autorisation").click(guard(lambda k,p,c:(v.authorize(k,p,c),v.catalogue(),False)),[key,proof,confirm],[status,inventory,confirm],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
        export=gr.File(label="WAV à importer dans Montage ou Multipiste",interactive=False)
        gr.Button("Préparer le WAV complet pour le montage").click(guard(v.export_original),key,export,api_visibility="private")
        gr.Button("Préparer uniquement la séquence sélectionnée").click(guard(v.export_segment),[key,sid],export,api_visibility="private")
        remove=gr.Checkbox(value=False,label="Confirmer le retrait du droit de réutilisation")
        gr.Button("Révoquer l’autorisation").click(guard(lambda k,c:(v.revoke(k,c),v.catalogue(),None,False)),[key,remove],[status,inventory,export,remove],api_visibility="private",concurrency_id="voix-eleves",concurrency_limit=1)
