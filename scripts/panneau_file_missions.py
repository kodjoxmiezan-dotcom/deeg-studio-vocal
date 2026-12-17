"""Gestion de la file durable des réalisateurs."""
import file_missions as q

def installer(gr):
    with gr.Tab("File de missions",id="queue-missions"):
        gr.Markdown("### Productions en file permanente\nLes missions du réalisateur et du cinéma sont traitées une par une pour limiter la pression sur le GPU. Le worker poursuit les tâches tant que le processus du studio fonctionne. Ne lancez pas d'autres traitements GPU lourds simultanément dans les ateliers manuels.")
        with gr.Row():
            start=gr.Button("Démarrer / reprendre la file",variant="primary")
            stop=gr.Button("Arrêter après l'étape active")
            refresh=gr.Button("Actualiser")
        report=gr.JSON(label="État de la file et des missions",value=q.status)
        message=gr.Textbox(label="Information",interactive=False)
        gr.Markdown("### Réconciliation après interruption\nUne tâche dont l'état externe est incertain bloque la file. Ne relancez pas à l'aveugle. Arrêtez le worker et vérifiez l'ancien processus et la file ComfyUI/ACE.")
        key=gr.Number(label="Identifiant numérique de la tâche",precision=0,minimum=1)
        checked=gr.Checkbox(value=False,label="J'ai vérifié l'arrêt de tout ancien worker et que les calculs externes sont terminés ou contrôlés.")
        reconcile=gr.Button("Réconcilier l'état")
        abandon=gr.Button("Retirer de la file (ne supprime pas les médias)")
        def action(fn,*args):
            try:
                return fn(*args),q.status()
            except (ValueError,OSError,TypeError,KeyError) as exc:
                raise gr.Error(str(exc)) from None
        start.click(lambda:action(q.start),outputs=[message,report],api_visibility="private")
        stop.click(lambda:action(q.stop),outputs=[message,report],api_visibility="private")
        refresh.click(q.status,outputs=report,api_visibility="private")
        reconcile.click(lambda k,ok:action(q.release_after_check,k,ok),[key,checked],[message,report],api_visibility="private")
        abandon.click(lambda k,ok:action(q.abandon,k,ok),[key,checked],[message,report],api_visibility="private")
