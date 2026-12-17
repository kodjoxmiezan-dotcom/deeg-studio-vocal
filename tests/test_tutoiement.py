"""Régression : les textes d'interface élève et les consignes IA utilisent le tutoiement."""
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts"

def test_tutoiement_agents():
    for name in ("exercices_pedagogiques.py","exercices_complementaires.py","studio_pedagogique.py"):
        text=(S/name).read_text(encoding="utf8")
        assert "deuxième personne du singulier" in text
        assert "Ne vouvoie pas l'élève" in text
        assert "Conserve les citations et extraits du cours à l'identique" in text

def test_tutoiement_interface():
    for name,bad,good in [
        ("panneau_capsule_pedagogique.py","Choisissez une réponse","Choisis une réponse"),
        ("panneau_pedagogique.py","Votre réponse à l’exercice","Ta réponse à l’exercice"),
        ("panneau_classe_apprenant.py","Posez une question sur la leçon","Pose une question sur la leçon"),
        ("lecon_hors_ligne.html","Complétez votre réponse","Complète ta réponse"),
        ("lecon_hors_ligne.html","Comparez votre réflexion","Compare ta réflexion")]:
        text=(S/name).read_text(encoding="utf8")
        assert bad not in text and good in text
