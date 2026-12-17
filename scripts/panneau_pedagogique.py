"""Atelier de conception pédagogique et tuteur local."""
import studio_pedagogique as p
import planificateur_ia as planner
import json

def installer(gr):
    with gr.Tab("Studio pédagogique",id="pedagogie"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Apprendre en construisant.</h2><p>Du cours à la fiche pédagogique, de la méthode active au scénario de classe, puis à la remédiation.</p></div>')
        gr.Markdown("**Édition de conception.** La vidéo de classe neuronale n’est pas encore raccordée à ce parcours. Les fiches et dialogues IA utilisent uniquement un modèle local déjà installé.")
        with gr.Row():
            title=gr.Textbox(label="Titre de la leçon")
            discipline=gr.Textbox(label="Discipline",placeholder="Philosophie, mathématiques…")
            level=gr.Textbox(label="Niveau",placeholder="Terminale, 3e, CM2…")
        gr.HTML('<div class="studio-step"><h3>1 · Déposer les ressources</h3><p>Le modèle de fiche est propre à la discipline et à votre contexte.</p></div>')
        with gr.Row():
            course=gr.File(label="Contenu du cours",file_types=[".docx",".pdf",".txt",".md"],type="filepath")
            template=gr.File(label="Modèle de fiche pédagogique",file_types=[".docx",".pdf",".txt",".md"],type="filepath")
        rooms=gr.File(label="Références de salles de classe (facultatif, six images)",file_count="multiple",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        consent=gr.Checkbox(value=False,label="Autoriser le traitement local des documents.")
        project=gr.Dropdown(p.projects(),label="Projets pédagogiques enregistrés")
        status=gr.Markdown("Aucun projet sélectionné.")
        sources=gr.JSON(label="Sources et empreintes")
        def create(*args):
            r=p.create(*args)
            return gr.update(choices=p.projects(),value=r["id"]),"Sources enregistrées.",r["sources"]
        gr.Button("Créer le projet pédagogique",variant="primary").click(create,[title,discipline,level,course,template,consent,rooms],[project,status,sources],api_visibility="private")
        model=gr.Dropdown([],label="Agent pédagogique local (Ollama)")
        def refresh():
            try:return gr.update(choices=planner.models())
            except Exception:return gr.update(choices=[])
        gr.Button("Détecter les agents disponibles").click(refresh,outputs=model,api_visibility="private")
        gr.HTML('<div class="studio-step"><h3>2 · Étudier le modèle et produire la fiche</h3><p>Vérifiez les rubriques et leur ordre. Aucun canevas universel imposé.</p></div>')
        rubrics=gr.Textbox(label="Rubriques du modèle — une par ligne, modifiables",lines=6)
        evidence=gr.JSON(label="Extraits justificatifs du modèle")
        confirmed=gr.Checkbox(value=False,label="Je valide les rubriques et leur ordre.")
        def analyze(k,m):
            names,rows=p.analyze(k,m)
            return names,rows,False
        gr.Button("Analyser le modèle").click(analyze,[project,model],[rubrics,evidence,confirmed],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        preview=gr.Markdown("La fiche apparaîtra ici après génération.")
        with gr.Accordion("Édition structurée de la fiche et des phases",open=False):
            draft=gr.Code(language="json",label="Fiche et déroulement actif — modifiables",lines=18)
        def prepare(k,m,r,ok):
            raw=p.draft(k,m,r,ok)
            return raw,p.preview(raw),False
        approve=gr.Checkbox(value=False,label="Je valide pédagogiquement cette fiche et ses réponses attendues.")
        gr.Button("Produire la fiche pédagogique",variant="primary").click(prepare,[project,model,rubrics,confirmed],[draft,preview,approve],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.HTML('<div class="studio-step"><h3>3 · Préparer la classe et la narration</h3><p>Questionnement, réponse partielle, relance, construction collective, prise de notes et exercices.</p></div>')
        narration=gr.Dataframe(headers=["Phase","Intervenant","Action","Texte / indication"],datatype=["number","str","str","str"],interactive=False,wrap=True)
        def accept(k,d,ok):
            rows=p.approve(k,d,ok)
            return [[r["phase"],r["role"],r["action"],r["texte"]] for r in rows],False
        gr.Button("Valider et préparer la narration").click(accept,[project,draft,approve],[narration,approve],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        fiche_file=gr.File(label="Fiche modifiable (Markdown)",interactive=False)
        script_file=gr.File(label="Fiche de narration structurée (JSON)",interactive=False)
        gr.Button("Exporter les documents validés").click(p.export,project,[fiche_file,script_file],api_visibility="private")
        def load(k):
            if not k:return "",[], "", "",False,False,[],""
            r=p.read(k)
            x=r.get("approved") or r.get("draft")
            rows=p.narration(r) if r.get("approved") else []
            return r["state"],r["sources"],"\n".join(r.get("rubrics",[])),json.dumps(x,ensure_ascii=False,indent=2) if x else "",False,False,[[a["phase"],a["role"],a["action"],a["texte"]] for a in rows],p.preview(json.dumps(x,ensure_ascii=False)) if x else ""
        project.change(load,project,[status,sources,rubrics,draft,confirmed,approve,narration,preview],api_visibility="private")
        gr.HTML('<div class="studio-step"><h3>4 · Comprendre, s’exercer et progresser</h3><p>Prototype du tuteur sur la fiche validée. Les exercices proposés doivent être vérifiés avant une diffusion scolaire.</p></div>')
        question=gr.Textbox(label="Question de l’apprenant",lines=2)
        explanation=gr.Textbox(label="Explication et feedback",lines=5,interactive=False)
        hint=gr.Textbox(label="Indice",interactive=False)
        exercise=gr.Textbox(label="Exercice de vérification",interactive=False)
        citation=gr.Textbox(label="Appui exact dans le cours",interactive=False)
        answer=gr.Textbox(label="Votre réponse à l’exercice",lines=3)
        def feedback(k,m,q,a="",prev=""):
            x=p.tutor(k,m,q,a,prev)
            return x["explication"],x["indice"],x["exercice"],x["extrait_cours"],""
        gr.Button("Demander une explication").click(feedback,[project,model,question],[explanation,hint,exercise,citation,answer],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Button("Vérifier ma réponse et poursuivre",variant="primary").click(feedback,[project,model,question,answer,exercise],[explanation,hint,exercise,citation,answer],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
