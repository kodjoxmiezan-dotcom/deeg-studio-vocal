# Lot 02 — ComfyUI et ACE-Step

Le studio conserve ses ateliers Codex. L'onglet Génération IA est un point d'accès commun aux workflows ComfyUI approuvés. Il ne remplace ni le moteur d'images SD-Turbo existant ni les connecteurs LTX/PixVerse.

## Installation et utilisation
1. Installer ComfyUI depuis https://github.com/Comfy-Org/ComfyUI sur un ordinateur de confiance. Pour le mode local, démarrer son serveur sur 127.0.0.1:8188. Ne pas exposer le port directement à Internet.
2. Pour un serveur privé, configurer EBOULE_COMFY_URL (HTTPS) et EBOULE_COMFY_TOKEN (jeton du proxy d'accès). Le proxy doit vérifier le jeton et isoler les données des utilisateurs. Aucune clé ne doit figurer dans les profils.
3. Dans Génération IA, cliquer sur Ajouter le profil ACE-Step. Cela copie uniquement le JSON du profil, sans télécharger de poids. Installer séparément les quatre fichiers de modèle indiqués dans le profil, dans les dossiers ComfyUI correspondants.
4. Choisir un moteur, vérifier sa disponibilité, décrire la musique, indiquer éventuellement les paroles et la durée. Confirmer les frais éventuels puis lancer une seule fois.
5. Sélectionner la tâche conservée sur disque et vérifier/récupérer le résultat. Les sorties compatibles apparaissent dans Mes créations. La production doit être terminée côté ComfyUI ; la tâche peut être consultée après redémarrage du studio.

## Autres workflows
Le dossier local comfy-studio/profils accueille des profils JSON de confiance. Exporter un workflow ComfyUI au format API (pas le graphe visuel), et l'encapsuler dans un objet contenant kind (image, audio ou video), graph (le graphe API), bindings (dictionnaire des paramètres prompt, lyrics, seed, duration vers une liste de couples identifiant de nœud et nom de champ). Les sorties doivent être enregistrées par des nœuds Save compatibles. Les profils LTX et Wan doivent être préparés selon la version installée et testés. Les références média doivent pour l'instant être présentes sur le serveur ; le transfert d'images de référence n'est pas encore intégré. Les vidéos sont récupérées en MP4 et l'audio en WAV/MP3 ; maximum 256 Mio par fichier.

## Précautions
Les graphes et les nœuds personnalisés sont du code de confiance : même en mode local ils peuvent appeler Internet. Examiner les workflows, utiliser un environnement isolé et interdire les connexions sortantes pour un mode strictement hors ligne. Pas de relance automatique après une soumission incertaine. Les coûts de location GPU et les licences commerciales restent à vérifier. Le pilote ne dispose pas encore de contrôle d'accès multiutilisateur, ni de synchronisation collaborative. Ne pas le présenter comme une installation GPU réelle qualifiée.

Profil musical adapté du workflow public ComfyUI : https://comfy.org/hub/workflows/ace-step-1-5-music-generation-workflow-f93775fd8ce0/
