# ÉBOULÉ STUDIO — qualification des moteurs et hébergement pilote

Cette branche préserve les ateliers et installateurs de la branche de livraison du 18 décembre 2026.
Un moteur détecté n'est pas un moteur qualifié. Un échantillon de CI ne prouve pas la qualité artistique,
la prononciation ivoirienne, le débit sur Mac/Windows ni l'autorisation commerciale.

## Recette des moteurs

- Piper : voix de synthèse française publique Tom, CPU, fichiers ONNX et JSON à placer localement
  dans `.modeles/piper/`. Vérifier la licence du modèle et les conditions de Piper avant redistribution.
- Faster-Whisper Tiny : dossier `.modeles/whisper/tiny/`, tokenizer local obligatoire,
  vocabulaire JSON **ou TXT**. Le préprocesseur personnalisé n'est pas obligatoire pour Tiny.
- Les deux essais sont accessibles dans Installation et qualification. L'essai Whisper utilise
  la phrase synthétique générée par Piper, jamais un enregistrement personnel.
- Le workflow GitHub `qualification-moteurs-hebergement.yml` télécharge uniquement
  deux modèles publics de révisions fixées, lance l'inférence CPU hors ligne et produit le rapport
  avec versions, poids SHA-256, échantillon WAV et sous-titres. Aucun secret requis.
- Ollama, SD-Turbo et Chatterbox : conserver les essais locaux existants et qualifier sur machine
  réelle, avec autorisation de la voix pour Chatterbox.
- ComfyUI/ACE-Step, ACE Music, Seed-VC/Demucs, Wan-Dancer, InfiniteTalk :
  connecteurs existants, validation des profils, modèles et sorties réelles encore requise.
- Mondo : détecté seulement, connecteur de production non livré.
- LTX et PixVerse : intégrations historiques distinctes ; aucun appel à un service payant sans accord.

Le rapport de CI est distinct de la recette de production. Ni poids, ni voix personnelles,
ni corpus, ni jetons, ni journaux d'accès privés ne doivent être versionnés.

## Hébergement Render — pilote de pilotage/validation, pas de GPU

`render.yaml` prépare un web service gratuit sur la branche
`studio-moteurs-hebergement-20261218`, en région Frankfurt.
Le plan gratuit peut se mettre en veille ; ni disque persistant, ni service GPU,
ni facturation automatique, ni base de données ne sont provisionnés. Le TLS public
doit être terminé par l'hébergeur. Ne pas exposer le port Python en HTTP sur Internet.

1. Dans Render, autoriser uniquement le dépôt GitHub concerné et importer le Blueprint
   depuis cette branche. Choisir le service gratuit, sans autre ressource payante.
2. Vérifier que Render fournit HTTPS et que `/healthz` retourne 200.
   La page d'accueil, le manifest et le service worker publics ne contiennent aucun document pédagogique.
3. Le secret `EBOULE_GATEWAY_TOKEN` est généré par Render ; le consulter dans son espace privé,
   ne jamais le coller dans GitHub ou une conversation. La PWA demande ce jeton et ne le conserve pas.
4. Sans amont, les API protégées retournent 503, ce qui est volontaire : aucune opération fictive.
5. Démarrer le véritable serveur `scripts/serveur_mobile.py` sur le studio privé, avec un
   jeton indépendant `EBOULE_REVIEW_TOKEN`. Publier uniquement ce serveur sur un domaine HTTPS
   privé/authentifié via un tunnel sécurisé ou reverse proxy administré. Ne pas exposer Ollama,
   ComfyUI, les répertoires, ou l'interface Gradio directement.
6. Dans Render, ajouter **en variables secrètes** `EBOULE_STUDIO_ORIGIN` (origine HTTPS seulement,
   sans chemin) et `EBOULE_STUDIO_UPSTREAM_TOKEN` (le jeton du serveur studio).
   Le client ne reçoit jamais le jeton amont. Tester depuis un téléphone : connexion, liste,
   estimation, soumission autorisée, suivi, lecture d'une vidéo de test et décision.
7. Le studio privé reste la source de vérité ; la passerelle ne garde aucun média ou historique.
   L'amont voit les requêtes autorisées ; le trafic traverse Render, donc obtenir l'accord
   sur l'hébergement avant utilisation de contenus privés. Ne jamais y soumettre de données d'élèves
   avant validation de la politique de données. Pour production multiutilisateur,
   ajouter comptes individuels, rôles, révocation et supervision.

Le déploiement effectif exige un compte hébergeur relié au dépôt. Le raccordement du studio
exige une origine HTTPS réelle et des secrets configurés par l'administrateur. Les 43 ateliers
complets restent sur le poste de production jusqu'à la qualification d'un hébergement de calcul.
