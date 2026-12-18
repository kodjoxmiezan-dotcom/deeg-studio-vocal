# ÉBOULÉ STUDIO — candidat de livraison multiplateforme
## Principe
Un seul studio principal (8 univers, 43 ateliers, y compris le contrôle local PED.09). Les clients légers pilotent le serveur Web privé ; les calculs et sources privées restent sur le poste qui exécute les moteurs. Aucun lancement commercial, aucune API payante ni publication de documents privés.

## Démarrage et plateformes
- Windows : le setup graphique de socle installe Python/FFmpeg et les dépendances du studio. Le statut reste pilote jusqu'à qualification de chaque moteur. Le client EXE léger autonome requiert un serveur HTTPS déjà actif.
- Mac Apple Silicon et Intel : DMG avec .app, client HTTPS léger. Le moteur principal peut être démarré depuis les scripts locaux sur Mac ; ce n'est pas encore une installation intégrale autonome des modèles.
- Android : APK de test signé par clé debug. Entrer l'adresse HTTPS du serveur privé ; ne jamais contourner une alerte TLS.
- iPhone/iPad : PWA dans Safari, menu Partager > Sur l'écran d'accueil. Aucun IPA signé Apple n'est livré.
- Web : dans le studio desktop, atelier Validation mobile > Démarrer le pilotage privé. Essai local sur le même poste ; accès d'un autre appareil en mode réseau privé HTTPS avec certificat et clé disponibles sur ce poste. Saisir le jeton temporaire affiché dans le client. Arrêter le serveur pour révoquer le jeton. Les missions exigent un preset local autorisé (voir GUIDE_PILOTAGE_MOBILE.md). Le mode hors connexion ne conserve que l'interface publique, pas les données.
- Un hébergement distant opérationnel nécessite un serveur privé, une URL HTTPS, un certificat reconnu et la configuration des moteurs/ressources. Il n'est pas créé automatiquement.

## Pack pédagogique privé
Décompresser le ZIP PED.09 d'origine sous `.pedagogie-privee/EBOULE_CLASSE_IA_PED09` dans le dossier du studio, ou définir EBOULE_PED09_DIR avant démarrage. Ouvrir Pédagogie > Manuel FP — contrôle privé. Le moteur vérifie le corpus, les 3 sources et le plan. Les deux sélections C2L1 restent bloquées tant que l'utilisateur n'enregistre pas leur approbation explicite dans le pack PED.09. Le contrôle ne produit aucun film ni corrigé. Ne pas verser ce dossier sur GitHub. Aucun plan non validé ne peut être considéré admissible.

## Limites et qualification
Un build vert ne certifie pas la génération IA, les drivers, le GPU, les modèles, l'installation physique ni la signature commerciale. Tester sur Android, iPhone/iPad, Windows 11 et les deux Mac, et effectuer les essais audio/vidéo réels avant diffusion. Le setup Windows installe le socle sans terminal utilisateur, mais les moteurs externes et poids restent à qualifier. Les clients n'embarquent pas les moteurs IA.
