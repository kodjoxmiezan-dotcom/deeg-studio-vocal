"""Atelier de cinéma animé, avec reprises explicites."""
import cinema_agents as cinema
import casting_heritage as cast
import planificateur_ia as planner
import benchmark_cinema as bench
import file_missions as queue

def installer(gr):
    with gr.Tab("Cinéma animé",id="cinema-anime"):
        gr.Markdown("### Dialogue animé par les agents\nUn portrait et une voix autorisée par personnage. Les répliques sont synthétisées, puis le profil vidéo local reçoit chaque portrait et sa piste audio. Le montage alterne les locuteurs. La synchronisation labiale et l'identité restent à vérifier visuellement.")
        model=gr.Dropdown([],label="Scénariste Ollama local")
        voices=gr.Dropdown(cast.choices(),multiselect=True,label="Voix (2 à 4 personnes distinctes)")
        portraits=gr.File(label="Portraits dans l'ordre des voix",file_count="multiple",file_types=[".png",".jpg",".jpeg",".webp"],type="filepath")
        profile=gr.Dropdown(cinema.profiles(),label="Profil ComfyUI image + audio local")
        refresh=gr.Button("Détecter les moteurs et les voix")
        brief=gr.Textbox(label="Mission",lines=4,max_length=2000)
        consent=gr.Checkbox(value=False,label="J'autorise les synthèses locales et dispose des droits sur les voix et portraits.")
        with gr.Accordion("Performances et estimation",open=False):
            n=gr.Slider(2,12,value=4,step=1,label="Nombre estimé de répliques")
            secs=gr.Slider(2,120,value=20,step=1,label="Durée estimée du produit (s)")
            estimate=gr.Button("Estimer à partir de l'historique")
            benchmark=gr.Button("Mesurer l'encodage sur cet ordinateur")
            perf=gr.JSON(label="Mesures et délai indicatif")
            estimate.click(bench.estimate,[profile,n,secs],perf,api_visibility="private")
            benchmark.click(bench.benchmark,outputs=perf,api_visibility="private",concurrency_id="cinema",concurrency_limit=1)
        launch=gr.Button("Confier le film aux agents",variant="primary")
        job=gr.Dropdown(cinema.jobs(),label="Missions enregistrées")
        reload=gr.Button("Actualiser les missions")
        inspect=gr.Button("Consulter")
        confirmed=gr.Checkbox(value=False,label="J'ai vérifié qu'aucune autre exécution n'est active.")
        resume=gr.Button("Reprendre le calcul")
        approve=gr.Button("Valider le film")
        report=gr.JSON(label="Rapport et étapes (Consulter pour actualiser)")
        video=gr.Video(label="Film à valider",interactive=False)
        files=gr.File(label="Audio et sous-titres",file_count="multiple",interactive=False)
        def detect():
            try:
                models=planner.models()
            except (ValueError,OSError,KeyError,TypeError):
                models=[]
            return gr.update(choices=models),gr.update(choices=cast.choices()),gr.update(choices=cinema.profiles())
        def show(rec):
            out=rec.get("output",{})
            return rec,out.get("video"),[out[k] for k in ("audio","srt") if k in out]
        def run(*args):
            try:
                key=cinema.create(*args)
                queue.enqueue("cinema",key)
                queue.start()
                return gr.update(choices=cinema.jobs(),value=key),*show(cinema.read(key))
            except Exception as exc:
                raise gr.Error(str(exc)) from None
        refresh.click(detect,outputs=[model,voices,profile],api_visibility="private")
        launch.click(run,[brief,model,voices,portraits,profile,consent],[job,report,video,files],
                     api_visibility="private",concurrency_id="cinema",concurrency_limit=1,trigger_mode="once")
        reload.click(lambda:gr.update(choices=cinema.jobs()),outputs=job,api_visibility="private")
        inspect.click(lambda k:show(cinema.read(k)),job,[report,video,files],api_visibility="private")
        def manual_resume(k,ok):
            queue.assert_manual("cinema",k)
            return show(cinema.resume(k,ok))
        resume.click(manual_resume,[job,confirmed],[report,video,files],
                     api_visibility="private",concurrency_id="cinema",concurrency_limit=1,trigger_mode="once")
        approve.click(lambda k:show(cinema.validate(k)),job,[report,video,files],
                     api_visibility="private",concurrency_id="cinema",concurrency_limit=1)
