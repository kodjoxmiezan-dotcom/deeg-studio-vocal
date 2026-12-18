# ÉBOULÉ STUDIO — qualification intégrale, phase 2

La branche de qualification préserve la dernière recette de 203 tests et les deux
preuves CPU Piper/Whisper. Les exécutions sont effectuées par les runners standards
GitHub Actions du dépôt public, sans secrets, GPU payant ou API d'inférence commerciale.
Les modèles restent hors du dépôt. Seuls les résultats synthétiques sont publiés en
artefacts temporaires (7 jours).

Le workflow Qualification réelle des moteurs restants lance cinq jobs indépendants :
* Ollama : un scénario réel Qwen2.5 local avec deux scènes et validation du schéma.
* HTDemucs : séparation locale de deux pistes d'un signal synthétique original.
* SD-Turbo : une image neurale réelle CPU avec les poids publics à révision fixe.
* Chatterbox V3 : clonage de référence **synthétique Piper**, pas une identité réelle.
* ComfyUI : vérification du vrai protocole serveur, classes, soumission et récupération
  PNG avec des nœuds centraux. Cet essai non neuronal ne qualifie pas ACE-Step, la danse ou la vidéo.

Les échecs restent explicites ; aucune relance ni substitution automatique. Les
qualifications artistiques et la fidélité des voix africaines exigent des essais
humains ultérieurs. Vérifier les licences avant redistribution/commercialisation.

Le Blueprint Render pilote pointera vers cette branche. Il ne provisionne pas
de moteur GPU ni ressource payante. Le compte Render, son accès au dépôt, et un
véritable amont HTTPS privé restent nécessaires. Le portail ne peut pas prétendre
faire des inférences tant que l'amont n'est pas raccordé.
