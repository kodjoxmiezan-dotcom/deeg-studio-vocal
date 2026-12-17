import voix_afrique as v
import json

def installer(gr):
    with gr.Tab("Voix africaines",id="voix-afrique"):
        gr.Markdown("### Patrimoine vocal privé\nLes 100 cibles sont un plan de recrutement. Seules les voix adultes autorisées pour clonage et exploitation commerciale, testées et approuvées à l'écoute, apparaissent dans le casting. Le chant nécessite une qualification distincte.")
        targets=v.targets()
        key=gr.Dropdown([(x["id"]+" · "+x["pays"]+" · "+x["usage"]+" · "+x["profil"],k) for k,x in targets.items() if x["usage"] in v.SPOKEN],label="Cible parlée")
        name=gr.Textbox(label="Nom artistique")
        speaker=gr.Textbox(label="Identifiant stable du locuteur (même identifiant pour ses différents styles)")
        src=gr.Audio(type="filepath",label="Référence locale")
        start=gr.Number(value=0,minimum=0,label="Début de l'extrait de 10 s")
        rights=gr.Textbox(label="Provenance, autorisation de clonage et licence commerciale (référence du contrat)",lines=3,max_length=1000)
        adult=gr.Checkbox(value=False,label="Locuteur adulte confirmé.")
        commercial=gr.Checkbox(value=False,label="Droits commerciaux explicites vérifiés.")
        consent=gr.Checkbox(value=False,label="Consentement explicite du locuteur au clonage et à cet usage.")
        enroll=gr.Button("Importer la référence")
        status=gr.Textbox(label="État",interactive=False)
        inventory=gr.JSON(value=v.inventory,label="Inventaire (sans référence privée)")
        def add(*args):return v.enroll(*args),v.inventory()
        enroll.click(add,[key,name,speaker,src,start,rights,adult,commercial,consent],[status,inventory],api_visibility="private",concurrency_id="afrique",concurrency_limit=1)
        test_ok=gr.Checkbox(value=False,label="Autoriser l'essai local.")
        test=gr.Button("Produire un essai vocal")
        sample=gr.Audio(label="Écouter l'essai",interactive=False)
        report=gr.JSON(label="Contrôle technique")
        digest=gr.Textbox(label="Empreinte de l'essai",interactive=False)
        def qualify(k,ok):
            r,p=v.qualify(k,ok)
            return r,p,r["sample_sha256"],v.inventory()
        test.click(qualify,[key,test_ok],[report,sample,digest,inventory],api_visibility="private",concurrency_id="afrique",concurrency_limit=1)
        approved=gr.Checkbox(value=False,label="J'ai écouté cet essai et validé accent déclaré, naturel, prononciation et droits.")
        approve=gr.Button("Homologuer")
        def accept(k,d,ok):return v.approve(k,d,ok),v.inventory(),False
        approve.click(accept,[key,digest,approved],[status,inventory,approved],api_visibility="private",concurrency_id="afrique",concurrency_limit=1)
        remove_ok=gr.Checkbox(value=False,label="Confirmer le retrait du casting.")
        remove=gr.Button("Révoquer")
        remove.click(lambda k,ok:(v.revoke(k,ok),v.inventory(),False),[key,remove_ok],[status,inventory,remove_ok],api_visibility="private",concurrency_id="afrique",concurrency_limit=1)
        gr.Markdown("### Casting automatique de 1 à 4 rôles parlés\nUne ligne par rôle : pays | usage | profil. La sélection est exacte et ne réutilise pas le même locuteur. Aucun remplacement silencieux.")
        requests=gr.Textbox(label="Rôles",placeholder="Côte d’Ivoire | dialogue naturel | féminin",lines=4)
        result=gr.JSON(label="Identifiants sélectionnés")
        def select(text):
            rows=[]
            for line in text.splitlines():
                if not line.strip():continue
                parts=[x.strip() for x in line.split("|")]
                if len(parts)!=3:raise gr.Error("Trois champs par ligne requis.")
                rows.append(dict(zip(("pays","usage","profil"),parts)))
            return v.select(rows)
        gr.Button("Sélectionner les voix").click(select,requests,result,api_visibility="private")
