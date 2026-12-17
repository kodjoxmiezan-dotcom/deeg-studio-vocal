# Lot 01 — socle hybride

Base : version Codex main 9ab0dc449f et branche projets a7d2834c6f. Ne pas remplacer la copie Windows sans diff des modifications locales. Le tableau de bord, la bibliothèque et les ateliers restent en place.

## Utilisation
- Onglet **Moteurs et GPU** : diagnostic CPU, RAM, CUDA/ROCm/MPS et sondage réel des encodeurs.
- **Images** : automatique local, CPU, GPU explicite ou serveur GPU privé. Le mode automatique n'envoie rien à Internet. SD-Turbo doit être installé localement sur le moteur choisi. Le GPU forcé signale son absence.
- **Montage** : CPU par défaut (qualité CRF existante), encodage matériel facultatif, repli CPU. L'accélération de l'encodage ne signifie pas que les filtres sont calculés sur GPU. Les profils matériels utilisent un débit cible 8 Mbit/s.
- Aucun changement des API payantes existantes ; elles conservent leurs autorisations spécifiques.

## Serveur privé pilote
Installer les dépendances de l'atelier Images et les poids SD-Turbo autorisés sur un serveur GPU de confiance. Configurer EBOULE_WORKER_TOKEN (secret aléatoire, au moins 32 caractères) côté serveur et client, puis lancer scripts/worker_hybride.py. Le worker HTTP écoute uniquement sur 127.0.0.1:7861. Pour une connexion distante, utiliser un proxy HTTPS authentifié / tunnel privé avec restrictions d'accès, limites de requêtes et délais. Ne pas publier le port HTTP. Configurer EBOULE_WORKER_URL côté client (HTTPS, ou HTTP boucle locale pour test). Vérifier le serveur depuis le studio. Aucun envoi de voix ni de projet par ce worker ; seul le texte de l'image et sa graine sont transmis après consentement.

Le pilote est synchrone, mono-travail, sans tarification intégrée. Les serveurs externes peuvent facturer la location du GPU. Les tests utilisent un moteur d'images simulé et un vrai aller-retour HTTP local ; ils ne prouvent pas les performances sur GPU physique.

## Reste du lot
Diff local Codex non publié, tests GPU Windows/macOS, installation sur serveur réel, profil ComfyUI, Wi-Fi collaboratif et synchronisation des projets. Ne pas exposer l'interface Gradio sur le réseau sans authentification et isolation des fichiers. APK et équipe relèvent des prochains lots.
