"""Tableau des ressources de calcul privées."""
import pool_calcul as p

def installer(gr):
    with gr.Tab("Calcul distribué",id="pool-calcul"):
        gr.Markdown("### Pool de GPU privés\nLes machines doivent être configurées par l'administrateur. Ce pilote répartit des images indépendantes, pas les calculs d'un même modèle. Aucune API commerciale automatique.")
        consent=gr.Checkbox(value=False,label="Autoriser les diagnostics et l'envoi des descriptions aux serveurs privés configurés.")
        status=gr.JSON(label="Machines et mesures")
        gr.Button("Détecter les machines configurées").click(p.status,consent,status,api_visibility="private")
        prompts=gr.Textbox(label="Une description par ligne (24 maximum)",lines=6)
        seed=gr.Number(value=42,precision=0,label="Graine initiale")
        run=gr.Button("Distribuer les images",variant="primary")
        images=gr.Gallery(label="Images produites")
        report=gr.JSON(label="Rapport")
        def generate(text,seed,ok):
            rows=p.batch([x.strip() for x in text.splitlines() if x.strip()],int(seed),ok)
            return [x["file"] for x in rows if "file" in x],rows
        run.click(generate,[prompts,seed,consent],[images,report],api_visibility="private",concurrency_limit=1)
        name=gr.Textbox(label="Nom de la machine à réconcilier")
        confirm=gr.Checkbox(value=False,label="J'ai vérifié que l'ancien processus et le calcul distant sont arrêtés.")
        recover=gr.Button("Signaler une réservation interrompue")
        release=gr.Button("Libérer une réservation incertaine")
        msg=gr.Textbox(label="État",interactive=False)
        recover.click(p.recover,[name,confirm],msg,api_visibility="private")
        release.click(p.release,[name,confirm],msg,api_visibility="private")
