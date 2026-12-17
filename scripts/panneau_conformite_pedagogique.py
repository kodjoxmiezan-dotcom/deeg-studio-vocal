import fiche_word as word
import qualification_pedagogique as q
import scenarisation_pedagogique as s

def installer(gr):
    with gr.Tab("Conformité pédagogique",id="conformite-pedagogique"):
        gr.HTML('<div class="studio-hero"><span class="eyebrow">ÉBOULÉ CLASSE IA</span><h2>Respecter le modèle. Vérifier la séance.</h2><p>Produire le document Word et examiner la capsule avant diffusion.</p></div>')
        project=gr.Dropdown([],label="Fiche validée")
        gr.Button("Actualiser les projets").click(lambda:gr.update(choices=[(r["title"],r["project"]) for r in s.model_library()]),outputs=project,api_visibility="private")
        gr.Markdown("### 1 · Remplir votre canevas Word\nDans une copie du véritable modèle DOCX, insérez chaque marqueur seul dans son emplacement, par exemple [[R1]], [[R2]]. Les marqueurs suivent l'ordre des rubriques validées. [[TITRE]], [[DISCIPLINE]] et [[NIVEAU]] sont facultatifs. Le modèle d'origine reste intact.")
        table=gr.Dataframe(headers=["Marqueur à insérer","Rubrique validée"],datatype=["str","str"],interactive=False,wrap=True)
        gr.Button("Afficher la correspondance").click(word.mapping,project,table,api_visibility="private")
        model=gr.File(label="Copie DOCX annotée (ou modèle importé déjà annoté)",type="filepath",file_types=[".docx"])
        ok=gr.Checkbox(value=False,label="Je valide le canevas annoté et la fiche à y insérer.")
        file=gr.File(label="Fiche pédagogique Word",interactive=False)
        report=gr.JSON(label="Conformité de la structure")
        proof=gr.File(label="Rapport d'intégrité",interactive=False)
        gr.Button("Produire la fiche Word",variant="primary").click(word.fill,[project,model,ok],[file,report,proof],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
        gr.Markdown("Vérifiez la pagination et les débordements dans Word avant diffusion. La fidélité graphique n'est pas certifiée par le seul remplissage.")
        gr.Markdown("### 2 · Qualifier une phase filmée\nAssociez la vidéo et le rapport de montage du même storyboard. Visionnez le film avant de déclarer vos appréciations.")
        story=gr.Textbox(label="Storyboard validé")
        film=gr.Video(label="Vidéo de la phase")
        evidence=gr.File(label="Rapport de montage",type="filepath",file_types=[".json"])
        checks=[gr.Radio(list(q.STATES),label=label,value=None) for label in q.CRITERIA]
        notes=gr.Textbox(label="Observations, réserves et corrections",lines=4)
        consent=gr.Checkbox(value=False,label="J'ai réellement visionné et examiné la phase.")
        result=gr.JSON(label="Avis documenté")
        output=gr.File(label="Rapport de qualification",interactive=False)
        def review(k,b,v,r,n,o,*checks):return q.review(k,b,v,r,n,list(checks),o)
        gr.Button("Enregistrer l’avis",variant="primary").click(review,[project,story,film,evidence,notes,consent,*checks],[result,output],api_visibility="private",concurrency_id="pedagogy",concurrency_limit=1)
