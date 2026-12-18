"""Navigation professionnelle, sans supprimer les ateliers historiques."""
import shutil
from html import escape

GROUPS={
    "Pédagogie":[("Studio pédagogique intelligent","pedagogie"),("Scénarisation de classe","classe-storyboard"),("Capsules et exercices","capsule-pedagogique"),("Décors et distribution","decors-classe"),("Espace apprenant","espace-apprenant"),("Activités filmées et export","activites-export"),("Conformité pédagogique","conformite-pedagogique"),("Dossier de mission","dossier-pedagogique"),("Directeur pédagogique","directeur-pedagogique"),("Manuel FP — contrôle privé","fp-prive")],
    "Démarrer":[("Accueil","home"),("Mise en service","assistant-moteurs"),("Recette générale","recette-studio")],
    "Créer avec les agents":[("Réalisation autonome","creative"),("Missions IA","missions"),("Suivi des missions","queue-missions")],
    "Images, cinéma et danse":[("Images et affiches","img"),("Génération IA","comfy"),("Personnages et danse","danse"),("Cinéma animé","cinema-anime"),("Avatar illustré","ava"),("Retouches","retouches")],
    "Musique et voix":[("Musique instrumentale","mus"),("Voix et narration","voix"),("Ma voix","voice-profile"),("Voix africaines","voix-afrique"),("Voix DEEG","heritage-voices"),("Voix d’élèves","voix-eleves"),("Dialogues IA","dialogues-ia"),("Podcast en ligne","pod")],
    "Montage et qualité":[("Montage vidéo","edit"),("Montage musical","montage-musical"),("Multipiste","multi"),("Sous-titres IA","asr"),("Conseil de qualification","conseil-qualite"),("Mes créations","lib")],
    "Mobilité et équipes":[("Validation mobile","mobile-review"),("Collaboration","collaboration"),("Équipes et versions","equipes"),("Calcul distribué","pool-calcul")],
    "Configuration avancée":[("Moteurs et GPU","hybrid"),("Ressources gratuites","ressources-gratuites"),("LTX 2.5 — externe","ltx"),("PixVerse — externe","pix")],
}
CARDS=[
    ("01","creative","Créer avec les agents","Transformez un brief en clip, avec scénario, images, musique et contrôle de qualité."),
    ("02","voix","Musique et voix","Narration, voix personnelles, dialogues et patrimoine vocal africain."),
    ("03","danse","Personnages et danse","Composez une distribution ivoirienne, des tenues et des chorégraphies."),
    ("04","edit","Montage et production","Assemblez les images, la musique, la vidéo et les sous-titres."),
    ("05","conseil-qualite","Contrôler et corriger","Examinez une production et remplacez seulement un plan à corriger."),
    ("07","pedagogie","Studio pédagogique intelligent","Transformez un cours et votre modèle en fiche active, scénario et exercices de remédiation."),
    ("06","mobile-review","Pilotage et validation","Préparez les vidéos à visionner depuis les appareils connectés."),
]

def status():
    ff=bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
    return ("**Montage local :** "+("exécutables repérés" if ff else "prérequis absents")+
            "  ·  **Moteurs IA :** à vérifier dans Mise en service  ·  **Mode :** local par défaut")
def navigation(gr):
    with gr.Column(scale=1,min_width=230,elem_classes=["studio-sidebar"]):
        gr.HTML('<div class="nav-brand"><span class="eyebrow">ESPACE DE TRAVAIL</span><h3>Votre studio</h3><p>Choisissez un univers puis un atelier.</p></div>')
        group=gr.Radio(list(GROUPS),value="Démarrer",label="Univers",elem_id="studio-nav-group")
        workshop=gr.Dropdown(GROUPS["Démarrer"],value="home",label="Atelier",elem_id="studio-nav-workshop")
        open_button=gr.Button("Ouvrir l’atelier",variant="primary",elem_id="studio-nav-open")
        home=gr.Button("Retour à l’accueil",elem_id="studio-nav-home")
        setup=gr.Button("Mise en service",elem_id="studio-nav-setup")
        library=gr.Button("Mes créations",elem_id="studio-nav-library")
        gr.Markdown("**Mode personnel**\n\nLes médias restent sur votre poste pour les moteurs locaux. Les services externes restent des actions distinctes.")
    return group,workshop,open_button,home,setup,library

def connect(gr,tabs,controls):
    group,workshop,open_button,home,setup,library=controls
    def select_group(k):
        choices=GROUPS[k]
        return gr.update(choices=choices,value=choices[0][1])
    group.change(select_group,group,workshop,queue=False,api_visibility="private")
    def open_tab(k):
        if k not in {v for rows in GROUPS.values() for _,v in rows}:raise gr.Error("Atelier inconnu.")
        return gr.Tabs(selected=k)
    open_button.click(open_tab,workshop,tabs,queue=False,api_visibility="private")
    home.click(lambda:gr.Tabs(selected="home"),outputs=tabs,queue=False,api_visibility="private")
    setup.click(lambda:gr.Tabs(selected="assistant-moteurs"),outputs=tabs,queue=False,api_visibility="private")
    return library.click(lambda:gr.Tabs(selected="lib"),outputs=tabs,queue=False,api_visibility="private")

def accueil(gr,tabs):
    gr.HTML('<div class="studio-hero"><span class="eyebrow">AFRICA CREATIVE INTELLIGENCE</span><h2>Donnez vie à vos idées.</h2><p>De la première intention à la production finale : créez, écoutez, montez et validez vos contenus dans un même espace.</p><div class="hero-rule"></div><small>Nos visages · Nos voix · Nos musiques · Nos cultures</small></div>')
    gr.Markdown(status(),elem_classes=["studio-status"])
    with gr.Row():
        gr.Button("Créer une mission",variant="primary",elem_id="studio-go-creative").click(lambda:gr.Tabs(selected="creative"),outputs=tabs,queue=False,api_visibility="private")
        gr.Button("Vérifier mon installation",elem_id="studio-go-setup").click(lambda:gr.Tabs(selected="assistant-moteurs"),outputs=tabs,queue=False,api_visibility="private")
    gr.HTML('<div class="studio-section-title"><span class="eyebrow">ATELIERS</span><h2>Que souhaitez-vous créer ?</h2></div>')
    for i in range(0,len(CARDS),2):
        with gr.Row():
            for number,key,title,detail in CARDS[i:i+2]:
                with gr.Column(min_width=240,elem_classes=["studio-card"]):
                    gr.HTML(f'<div class="studio-card-copy"><span class="card-num">{number}</span><h3>{escape(title)}</h3><p>{escape(detail)}</p></div>')
                    gr.Button("Ouvrir "+title,size="sm",elem_id="studio-card-"+key).click(lambda k=key:gr.Tabs(selected=k),outputs=tabs,queue=False,api_visibility="private")
    gr.HTML('<div class="studio-section-title"><span class="eyebrow">MON ESPACE</span><h2>Retrouver et finaliser</h2></div>')
    with gr.Row():
        library=gr.Button("Mes créations",elem_id="studio-home-library").click(lambda:gr.Tabs(selected="lib"),outputs=tabs,queue=False,api_visibility="private")
        gr.Button("Suivi des missions").click(lambda:gr.Tabs(selected="queue-missions"),outputs=tabs,queue=False,api_visibility="private")
        gr.Button("Recette générale").click(lambda:gr.Tabs(selected="recette-studio"),outputs=tabs,queue=False,api_visibility="private")
    return library
