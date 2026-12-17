"""Direction artistique : fiches de conception, jamais des modèles ou médias existants."""
import json
from pathlib import Path

FILE=Path(__file__).with_name("catalogue_afrique.json")
POLICY=("Par défaut, privilégie les personnages africains, notamment ivoiriens, dans leur diversité et des contextes africains contemporains ou traditionnels précis. "
        "Respecte toute autre localisation explicitement demandée. Évite les caricatures et les mélanges culturels arbitraires. "
        "Pour les élèves ivoiriens du secondaire : cheveux naturels courts sans tresses (choix artistique), garçons en ensemble kaki classique, filles en chemisier blanc et jupe bleu marine longue à 11 cm au-dessus de la cheville. "
        "Dans les groupes mixtes, distingue les deux tenues. Les costumes de danse inspirés de l'école ne sont pas des uniformes officiels. "
        "Pour les mineurs, conserve des vêtements opaques et adaptés à l'âge, une gestuelle scolaire non sexualisée. "
        "Préserve les visages, coiffures, vêtements et décors entre les plans. Voix francophones africaines en priorité quand disponibles et autorisées, sans imiter arbitrairement un accent. "
        "Ne prétends pas qu'une voix ou une chorégraphie a été homologuée.")

def catalogue():
    data=json.loads(FILE.read_text(encoding="utf8"))
    if data["schema"]!=1:raise ValueError("Catalogue incompatible.")
    return data

def entries(kind):
    if kind not in ("characters","outfits","templates"):raise ValueError("Rubrique inconnue.")
    return {x["id"]:x for x in catalogue()[kind]}

def choices(kind):
    return [(v["label"],k) for k,v in entries(kind).items()]

def compose(template,character,outfit,brief=""):
    t=entries("templates").get(template)
    if not t:raise ValueError("Modèle de clip inconnu.")
    ch=entries("characters").get(character or t["character"])
    o=entries("outfits").get(outfit or t["outfit"])
    if not ch or not o:raise ValueError("Fiche inconnue.")
    if ch["age"]=="ado" and not o["school"]:
        raise ValueError("Dans ce pilote, sélectionnez une tenue scolaire ou chorégraphique adaptée aux élèves.")
    if ch["age"]=="adulte" and o["school"]:
        raise ValueError("Les adultes ne portent pas les uniformes élèves dans ces modèles.")
    if ch["id"] in ("eleve-g","eleve-f") and o["id"] in ("scolaire-g","scolaire-f","choreo-g","choreo-f") and ch["id"][-1]!=o["id"][-1]:
        raise ValueError("Choisissez la tenue correspondant à la fiche scolaire.")
    clothing=o["description"]
    visual=o["prompt"]
    if ch["id"] in ("chorale","danse-eleves"):
        if o["id"] in ("scolaire-f","scolaire-g"):
            clothing="Filles : "+entries("outfits")["scolaire-f"]["description"]+" Garçons : "+entries("outfits")["scolaire-g"]["description"]
            visual="Girls: "+entries("outfits")["scolaire-f"]["prompt"]+"; boys: "+entries("outfits")["scolaire-g"]["prompt"]
        elif o["id"] in ("choreo-f","choreo-g"):
            clothing="Filles : "+entries("outfits")["choreo-f"]["description"]+" Garçons : "+entries("outfits")["choreo-g"]["description"]
            visual="Girls: "+entries("outfits")["choreo-f"]["prompt"]+"; boys: "+entries("outfits")["choreo-g"]["prompt"]
    if not isinstance(brief,str) or len(brief)>2200:raise ValueError("Précisions limitées à 2200 caractères.")
    return ("Modèle : "+t["label"]+"\nPersonnages : "+ch["label"]+
            "\nTenue : "+clothing+"\nDécor : "+t["setting"]+"\nSon : "+t["sound"]+
            "\nSéquence : "+t["sequence"]+"\nRéférence textuelle visuelle : "+ch["prompt"]+"; "+visual+
            "\nDirection : continuité des personnages, authenticité culturelle, mouvements adaptés à l'âge et aux vêtements."+
            "\nPrécisions : "+brief.strip())[:5000]

def default_selection(template):
    t=entries("templates")[template]
    return t["character"],t["outfit"]


def voice_targets():
    data=json.loads(FILE.with_name("catalogue_voix_afrique.json").read_text(encoding="utf8"))
    return {"statut":data["statut"],"cibles":len(data["targets"]), "voix_nouvelles_homologuees":0,"profils":data["targets"]}
