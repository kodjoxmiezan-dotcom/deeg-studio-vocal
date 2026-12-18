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

## Essais sur moteurs lourds réels, au poste

Dans Installation et qualification, les commandes **Soumettre une fois** et
**Collecter la sortie sans relancer** permettent un essai ACE Music, ACE-Step,
Wan-Dancer ou InfiniteTalk sur la boucle locale. Pour les profils vidéo, l'administrateur
doit ajouter la propriété `"engine": "wan"` ou `"engine": "infinite"` et l'ensemble
des liaisons image/audio/prompt/durée. Le dossier input local de ComfyUI doit être
configuré. L'étiquette du modèle est déclarée par l'opérateur et ne prouve pas
l'identité des poids : contrôler le graphe et les fichiers réellement chargés.
Les références d'essai sont une illustration fictive et un audio de synthèse ;
elles ne valident pas la qualité du rendu humain.

Seed-VC : la nouvelle qualification appelle le même convertisseur que la
production, mais avec deux pistes Piper synthétiques. Configurer d'abord les
quatre chemins locaux et les poids auxiliaires du moteur hors connexion.
Mondo : diagnostic du serveur sur `127.0.0.1:8091/api/status` en lecture seule,
après autorisation explicite, sans charger les paramètres privés ni lancer un
rendu. La production et la qualification neuronale du backend Mondo restent
à effectuer dans Mondo avec backends exclusivement locaux et validation de coût.

HTDemucs : worker Python séparé, vrai modèle local ; E/S PCM standard au lieu
des backends audio variables de torchaudio, contrôle des durées et des niveaux.
