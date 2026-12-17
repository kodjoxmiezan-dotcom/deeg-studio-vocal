import dossier_pedagogique as d
import documents_pedagogiques as docs
import studio_pedagogique as p

def installer(gr):
    with gr.Tab("Dossier de mission",id="dossier-pedagogique"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Une mission, toutes ses ressources.</h2><p>Retrouvez les pièces et les livrables du projet, puis poursuivez l’étape suivante.</p></div>')
        project=gr.Dropdown(p.projects(),label="Projet pédagogique")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=p.projects()),outputs=project,api_visibility="private")
        overview=gr.Markdown("Choisissez un projet.")
        progress=gr.Dataframe(headers=["Élément","État"],datatype=["str","str"],interactive=False,wrap=True)
        story=gr.Dropdown([],label="Storyboards validés")
        bank=gr.Dropdown([],label="Banques principales")
        extra=gr.Dropdown([],label="Banques complémentaires")
        release=gr.Dropdown([],label="Parcours approuvés")
        ref=gr.Textbox(label="Références à copier dans les ateliers",lines=3,interactive=False)
        gr.Markdown("### Pièces complémentaires\nStockage local par projet. Les pièces ne sont pas transmises automatiquement aux agents. Les extraits du cours initial demeurent la source de validation.")
        files=gr.File(file_count="multiple",type="filepath",label="Documents, images, audios, vidéos ou ZIP")
        role=gr.Dropdown(list(d.ROLES),value=d.ROLES[0],label="Usage prévu")
        notes=gr.Textbox(label="Consignes relatives aux pièces",lines=2)
        consent=gr.Checkbox(value=False,label="Autoriser la copie locale et confirmer les droits d’utilisation.")
        inventory=gr.Dataframe(headers=["Nom","Type","Rôle","Taille (Mio)"],datatype=["str","str","str","number"],interactive=False,wrap=True)
        resource=gr.Dropdown([],label="Pièce à consulter")
        download=gr.File(label="Copie de la pièce",interactive=False)
        extracted=gr.Textbox(label="Texte extractible (Word, PDF textuel, TXT, Markdown)",interactive=False,lines=8)
        def refresh(k):
            if not k:return "Choisissez un projet.",[],*[gr.update(choices=[],value=None) for _ in range(5)],[]
            x=d.status(k);items=d.inventory(k)
            return "**"+x["title"]+"**\n\nProchaine étape : "+x["next"],x["rows"],*[gr.update(choices=x[k],value=None) for k in ("stories","banks","complement","releases")],gr.update(choices=[(v["name"]+" · "+v["role"],v["reference"]) for v in items],value=None),[[v["name"],v["kind"],v["role"],round(v["bytes"]/1024**2,2)] for v in items]
        outputs=[overview,progress,story,bank,extra,release,resource,inventory]
        project.change(refresh,project,outputs,api_visibility="private")
        gr.Button("Actualiser le dossier").click(refresh,project,outputs,api_visibility="private")
        def attach(k,f,r,n,ok):
            d.add(k,f,r,n,ok)
            return (*refresh(k),False,None)
        gr.Button("Enregistrer les pièces",variant="primary").click(attach,[project,files,role,notes,consent],[*outputs,consent,files],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        def references(*v):return "\n".join(x for x in v if x)
        for field in (story,bank,extra,release):field.change(references,[story,bank,extra,release],ref,api_visibility="private")
        gr.Button("Récupérer la pièce").click(d.retrieve,[project,resource],download,api_visibility="private")
        read_ok=gr.Checkbox(value=False,label="Autoriser la lecture textuelle locale.")
        gr.Button("Lire le document").click(d.inspect_text,[project,resource,read_ok],extracted,api_visibility="private")
        gr.Markdown("### Documents de travail\nExport standard de la fiche et du déroulement actif. Pour conserver les tableaux et styles de votre modèle annoté, utilisez Conformité pédagogique. Le PDF standard n’est pas une reproduction du canevas.")
        ok=gr.Checkbox(value=False,label="Confirmer l’export des contenus validés.")
        word=gr.File(label="Word modifiable",interactive=False);pdf=gr.File(label="PDF",interactive=False)
        gr.Button("Exporter Word et PDF").click(docs.documents,[project,ok],[word,pdf],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        project.change(lambda:("",None,"",False,None,None,False),outputs=[ref,download,extracted,read_ok,word,pdf,ok],api_visibility="private")
