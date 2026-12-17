# Éboulé Studio Hybrid — état cumulatif et lot 03

## Acquis
- Codex : tableau de bord existant, narration, images, musique, avatar, podcast, LTX/PixVerse, montage séquentiel, timeline, transitions, mouvements, export MP4.
- Prévisualisation et projets : versions locales, médias SHA-256, réouverture, aperçu navigateur indicatif.
- Lot 01 : diagnostic CPU/RAM/GPU, choix SD-Turbo CPU/CUDA/MPS, encodage matériel facultatif, serveur privé image pilote. Tests de code et HTTP simulé réussis.
- Lot 02 : connecteur ComfyUI, profil ACE-Step, tâches persistantes ; tests de protocole réussis dans le lot 02 bis, modèles réels non qualifiés.
- Lot 02 bis : SRT/TXT Faster-Whisper, références image ComfyUI, ZIP de projet portable avec contrôle d'intégrité ; tests réussis. ASR réel, GPU et collaboration simultanée non qualifiés.

## Lot 03
- Atelier Multipiste : utiliser un MP4 issu du montage existant comme fond, ajouter jusqu'à douze pistes indépendantes (vidéo/image superposée ou audio), position, taille, début, durée, volume. Les overlays vidéo sont muets ; ajouter leur audio séparément. Résolutions paysage 720p, 1080p, 4K. Sauvegarde et restauration locales, export FFmpeg. Pas encore de timeline graphique multipiste ni de prévisualisation temps réel des nouvelles pistes.
- OpenTimelineIO : installer requirements-multipiste.txt. Export de la composition avec pistes, gaps, références absolues aux médias locaux et métadonnées Éboulé. Les effets de placement et mixage ne sont pas garantis dans les éditeurs tiers. Le montage de base est aplati dans un seul clip. L'import OTIO et l'adaptateur MLT restent à réaliser.
- Retouches : agrandissement classique Lanczos (opérationnel sans IA), détourage U2-Net ONNX (CPU, poids local .modeles/u2net/u2net.onnx), Real-ESRGAN NCNN Vulkan (x4, binaire EBOULE_REALESRGAN_EXE et modèle x4plus .param/.bin dans .modeles/realesrgan), séparation Demucs CPU (module demucs, poids htdemucs dans .modeles/demucs, maximum 10 minutes). Modèles optionnels et à qualifier ; aucun téléchargement automatique.
- Les retouches produisent des fichiers dans Mes créations. Le détourage ne dépend pas d'un service rembg payant ; il utilise directement U2-Net local. Les licences du code, des poids et des dépendances doivent être vérifiées avant distribution commerciale.

## Reste à faire
1. Diff des modifications Codex locales et fusion après qualification ; aucun écrasement du main.
2. Lot 03 bis : édition graphique multipiste, aperçu, import OTIO, qualification MLT et effets, export des compositions portables avec médias, essais physiques des retouches IA.
3. Lot 04 : assistant IA local, LTX/Wan/LivePortrait/MuseTalk réels, génération et montage automatisés, audit des moteurs voix/chant/danse.
4. Lot 05 : collaboration authentifiée Wi-Fi et Internet, synchronisation avec conflits, rôles, fichiers et projets, reprise hors ligne.
5. Lot 06 : client multiplateforme réutilisant les moteurs existants ; Windows EXE, Android APK, macOS DMG, iPhone/iPad iOS/iPadOS et Web. Sur Apple mobile, traitements lourds déportés si nécessaire.
6. Lot 07 : compilation, signature, essais matériels, licences et distribution. Gratuité sans API ni abonnement obligatoire, mais matériel, énergie, serveur loué et distribution Apple peuvent coûter.

Références : https://github.com/AcademySoftwareFoundation/OpenTimelineIO ; https://mltframework.org/docs/mltxml/ ; https://github.com/danielgatis/rembg ; https://github.com/xinntao/Real-ESRGAN ; https://github.com/facebookresearch/demucs .

## Lot 04 — mise à jour cumulative
- 04 A : pilote clip illustré, contrôles techniques et voix préférentielle. Tests réussis (run 50046950262).
- 04 B : planificateur Ollama, schéma JSON, critique de scénario, registre de profils autorisés, réalisateur autonome et journal. Tests du lot en cours de qualification.
- 04 C : composition via profils ComfyUI et paroles générées ; moteur réel, ACE Flash, Remiqora, Mondo et chant au timbre personnel restent à qualifier/raccorder.
- 04 D : animation optionnelle par profil image→vidéo configuré ; profils Wan/LTX et danse/dialogues multi-personnages restent à qualifier.
- 04 E : critique de scénario et contrôle technique du MP4 ; qualité artistique, voix, lèvres et identité restent à vérifier par agents multimodaux.
- 04 F : atelier Ma voix existant ; référence personnelle non fournie, catalogue africain à constituer.
- 04 G : historique des durées et stratégies 2/4/6 plans ; benchmark initial, estimation par moteur, ordonnancement GPU global et quotas gratuits restent à développer.
- Tous les autres lots et plateformes restent inchangés. Voir GUIDE_REALISATEUR.md.

## Lot 04 C — suite du réalisateur autonome
- Lot 04 B : contrôles CI réussis, run 50048318201.
- Lot 04 C : API ACE Music locale et parcours Demucs → Seed-VC → mixage, référence préférentielle protégée. Tests en cours ; moteurs neuronaux réels à qualifier.
- Lot 04 E : comparaison lexicale optionnelle des paroles chantées via Faster-Whisper, sans seuil d'homologation. Contrôles visuels, vocaux et labiaux restent à compléter.
- Lots 04 D/F/G/H : profils animation réels, casting africain, benchmarks physiques, ressources gratuites distantes et ordonnancement global restent à développer. Voir GUIDE_CHANT_PERSONNEL.md.

## Lot 04 D/F — patrimoine vocal
- 04 C : CI réussie (50050399171).
- 04 F : catalogue historique DEEG conservé, import privé sans écrasement, essai vocal local ; références réelles à importer et qualifier, catalogue africain à étendre.
- 04 D : premier dialogue illustré multi-voix et sous-titres ; animation, lipsync et continuité visuelle restent à intégrer.
- Tests du nouveau lot à vérifier ; lots 03 bis, 04 E/G/H, 05–07 restent ouverts.

## Lot 04 F.3 — deux styles de la voix personnelle
- Lot 04 D/F : CI réussie (50052113820).
- Deux références réelles reçues et préparées dans un pack privé séparé ; voix calme préférentielle, voix animateur distincte ; aucun audio dans Git.
- Import ZIP contrôlé, sélection de style dans la narration, casting et compatibilité Seed-VC calme. Installation sur le poste local, essais neuronaux et choix automatique selon mission restent à qualifier.

## Lot 04 F.4 — qualification des styles personnels
- 04 F.3 : CI réussie (50055983282), pack privé préparé.
- Agent vocal : choix automatique par indications explicites, choix manuel prioritaire, cinq essais, contrôle acoustique et lexical facultatif, nouvelle tentative technique bornée, rapport local.
- Synthèse neuronale réelle, écoute et qualification du chant, casting africain et voix historiques à finaliser. Lots 03 bis, 04 D/E/G/H, 05–07 restent ouverts.

## Lot 04 D bis / E / G — cinéma audio-guidé
- 04 F.4 : CI réussie (50071074223).
- 04 D bis : connecteur vidéo audio+image local, atelier de cinéma animé 2–4 locuteurs alternés, checkpoints, empreintes et montage WAV/SRT/MP4. Profils neuronaux réels à installer et qualifier.
- 04 E : contrôle de décodage et de durée, pas de mesure effective de synchronisation labiale ni d'identité.
- 04 G : benchmark FFmpeg 720p et historique cinéma ; tests du nouveau lot à vérifier. Mesure des modèles et gestion globale GPU restent à développer.
- Lots 03 bis, 04 F.2, 04 H, 05–07 restent ouverts. Voir GUIDE_CINEMA_ANIME.md.

## Lot 04 G/H — industrialisation
- File SQLite commune aux réalisateurs cinéma et créatif, worker local, reprise des attentes, blocage des soumissions incertaines et tableau de supervision. Tests du lot à vérifier.
- Audit des offres gratuites Cloudflare/Hugging Face, aucun fournisseur connecté ; plafond dur et politique zéro dépense requis. Gestion globale du GPU et parallélisme restent à développer.
- Collaboration 05, clients 06 et qualification 07 restent ouverts. Voir GUIDE_INDUSTRIALISATION.md.

## Lot 05 A — partage collaboratif de versions
- 04 G.2 : CI réussie (50074365751).
- 05 A : serveur de partage en lecture seule, jeton privé, HTTPS réseau, contrôle SHA-256 et réception d'une copie modifiable ; protection des références originales par empreinte. Tests du lot à vérifier.
- 05 B : comptes, rôles, découverte réseau, coédition et synchronisation restent ouverts. Les appareils physiques et accès distants ne sont pas qualifiés. Lots 04 G.3/H et 06–07 restent ouverts. Voir GUIDE_COLLABORATION.md.

## Lot 05 B — espaces d'équipe et versions
- 05 A : CI réussie (50075820655).
- 05 B : membres individuels, jetons stockés par empreinte, lecteurs/éditeurs, révocation, historique immuable et contrôle des conflits HTTP 409, publication/réception d'archives. Tests du nouveau lot à vérifier.
- Limites : administration locale, accès à tous les espaces pour les membres de cette instance, rapprochement manuel, 128 Mio par archive, aucun réseau physique qualifié.
- 05 C : ACL par projet, coédition, découverte réseau et synchronisation hors ligne. 04 G.3/H et 06–07 restent ouverts. Voir GUIDE_EQUIPES.md.

## Lot 04 G.3 — pool privé d'images
- 05 B : CI réussie (50076999027).
- Pool de 8 serveurs privés configurés, diagnostics consentis, génération image parallèle, réservations persistantes et classement par temps mesurés. Atelier et réalisateur raccordés, tests du lot à vérifier.
- Pas de GPU physique distant qualifié, de verrou global ou de répartition audio/vidéo. 05 C, 04 H et 06–07 restent ouverts. Voir GUIDE_POOL_CALCUL.md.

## Lot 06 A — client Web mobile
- 04 G.3 : CI réussie (50078113523).
- Client Web responsive, publication explicite de MP4, accès par jeton et TLS, décision distante liée à SHA-256, application locale contrôlée et retrait. Tests du nouveau lot à vérifier.
- Pas de lancement distant de missions, de PWA installable ni d'APK/EXE/DMG/iOS natifs. Essais physiques et lots 04 D ter/E/F.2/G.4/H, 05 C, 06 B et 07 restent ouverts. Voir GUIDE_CLIENT_MOBILE.md.

## Lots 06 B / 04 H — pilotage mobile et fournisseur gratuit
- 06 A : CI réussie (50079832604).
- 06 B : demandes créatives via presets locaux, estimation, suivi, corrections sous forme de nouvelle mission et file persistante, contrôle d'idempotence. Tests du lot à vérifier.
- 04 H : connecteur SDXL-Lightning Cloudflare manuel désactivé par défaut, confirmation quotidienne du plan Free, plafond local de trois tentatives, blocage sur erreur, aucun repli facturable. Plan réel non vérifié, aucun appel externe effectué.
- Films mobiles, publication automatique, PWA et clients natifs, GPU physiques, catalogue vocal et qualification artistique restent ouverts. Voir GUIDE_PILOTAGE_MOBILE.md.

## Lot 06 C — clients installables pilotes
- 06 B / 04 H : CI réussie (50082845041).
- PWA : manifeste, icônes provisoires et cache limité au shell public, aucune API ni média privé en cache.
- APK et EXE : lanceurs HTTPS légers, workflow de compilation et SHA-256 ; succès des builds à vérifier. Pas de studio autonome ni de signature commerciale, ni de tests physiques.
- macOS DMG, Linux AppImage et iOS natifs, installation intégrale, 04 D ter/E/F.2/G.4, 05 C, 07 restent ouverts. Voir GUIDE_CLIENTS_INSTALLABLES.md.

## Lot 06 D — installation du socle et builds clients
- 06 C : CI réussie (50083949407), client EXE Windows compilé (artefact 17131275513), Android échoué sur sdkmanager absent.
- Correction SDK Android, installateur EXE du code studio avec manifeste et refus d'écrasement, préparation Python/FFmpeg séparée ; workflows DMG Intel/ARM et Linux tar.gz. Builds/tests à vérifier.
- Pas de modèles intégrés, de migration Codex, de signature commerciale ni de qualification physique. 04 D ter/E/F.2/G.4, 05 C, iOS natif, AppImage et 07 restent ouverts. Voir GUIDE_INSTALLATEUR_STUDIO.md.

## Lots 04 D ter / F.2 — direction artistique africaine
- 06 D : six builds réussis (50085020192), tests réussis (50085199520).
- 12 fiches personnages, 16 tenues, 8 presets de clips, politique culturelle du scénariste/critique et atelier de composition. Tests à vérifier.
- 100 cibles vocales documentées, aucune nouvelle voix homologuée. Mondo/Wan-Dancer, génération physique, voix réelles, installation moteurs et qualification artistique restent ouverts. Voir GUIDE_DIRECTION_AFRICAINE.md.

## Lot 04 D ter.2 — personnages réutilisables et danse
- Catalogue artistique : CI réussie (50090509691).
- Registre privé des personnages, variantes par tenue approuvées, connecteur ComfyUI image+musique de danse, extraction audio, reprise, montage MP4 et contrôle des durées. Tests du lot à vérifier.
- Wan-Dancer : profil spécifique et poids à installer et qualifier. Mondo : étude documentaire, pas de connecteur opérationnel. Aucun clip neuronal réel produit. 06 E installation assistée et 04 F.2 acquisition des voix restent ouverts. Voir GUIDE_CHOREGRAPHIE.md.

## Lot 06 E — assistant moteurs et qualification
- 04 D ter.2 : CI réussie (50102569629).
- Inventaire matériel et 10 moteurs, instructions ciblées, quatre essais explicites FFmpeg/Ollama/SD-Turbo/Chatterbox, rapports et empreintes. Tests du lot à vérifier.
- Installateur Windows actualisé : workflow ajouté. Aucun téléchargement automatique, installation réelle, qualification neuronale, intégration Mondo ou test physique revendiqué. Voir GUIDE_ASSISTANT_MOTEURS.md.

## Lot 04 D ter.3 — montage musical
- 06 E : CI réussie (50104085778), installateur Africa compilé (50104075048, artefact 17138742826).
- Analyse acoustique locale, import JSON de partition Mondo documentée, montage 2–12 vidéos avec musique originale, contrôle des durées et empreintes. Tests du nouveau lot à vérifier.
- Pas de génération Mondo ni de contrôle effectif des refrains, des mouvements ou de l'identité. Voix réelles et moteurs neuronaux à qualifier. Voir GUIDE_MONTAGE_MUSICAL.md.

## Lots 04 F.5 / E.2 — patrimoine vocal et casting
- 04 D ter.3 : CI réussie (50105001979).
- Registre local des voix africaines adultes autorisées, import, qualification acoustique et écoute liée à SHA-256, révocation, sélection exacte de 1 à 4 locuteurs distincts et raccordement aux choix historiques. Tests du lot à vérifier.
- Ressources TTS et corpus candidats documentés, aucune acquisition ni nouvelle voix réelle homologuée ; chant, modèles spécifiques ivoiriens et validation multimodale restent ouverts. Voir GUIDE_VOIX_AFRICAINES.md.

## Lots 04 E.3 / D ter.4 — conseil audiovisuel et révision ciblée
- Contrôles FFmpeg, cinq images échantillonnées, avis vision local facultatif structuré, empreinte du film et rapport. Révision d'un intervalle à 25 i/s avec contrôle du flux audio AAC et conservation de l'original. Tests à vérifier.
- Correction de la compatibilité cinéma avec le casting africain. Tests du lot vocal précédent à confirmer.
- Aucun moteur de vision réel, génération de plan correctif automatique, contrôle labial ou rythme corporel homologué. Voir GUIDE_CONSEIL_QUALITE.md.

## Lots 04 E.4 / 07 A — boucle de correction et recette
- Tests vocaux (50106060025) et conseil qualité (50107712601) réussis ; installateur Africa Qualité compilé (50107715955, artefact 17140639082).
- Critique facultative intégrée au directeur créatif, deux corrections locales maximum, conservation des images et du son, reprise persistante, comparaison indicative et validation liée à l'empreinte. Tests du lot à vérifier.
- Mission de recette documentée ; aucun clip neuronal réel, installation locale ou validation de danse/chant. Les clients mobiles, Wan-Dancer et Mondo génératif restent à raccorder à la boucle. Voir GUIDE_AUTOCORRECTION.md.

## Lots 07 B / 07 C — consolidation
- 04 E.4 : tests réussis (50108782853).
- Presets mobiles avec critique et corrections bornées, suivi qualité, idempotence après modification du preset, estimation historique distincte ; dossier de recette avec contrôle des empreintes. Tests à vérifier.
- Pas de publication automatique, de preuve neuronale physique, de danse ou chant labial réellement générés ; aucune migration Codex. Voir GUIDE_RECETTE_GENERALE.md.

## Lot 07 D.1 — nouvelle norme Windows personnelle
- 07 B/C : tests (50110003852) et compilation (50110003818) réussis.
- Exigence utilisateur : un EXE unique, tout télécharger/installer/configurer automatiquement, mot de passe personnel, présentation des ateliers et captures si disponibles, aucun CMD ni prérequis manuel ; réussite uniquement après contrôle intégral.
- Socle graphique expérimental : uv/Python/FFmpeg/bibliothèques automatiques, reprise, mot de passe salé et interface protégée, raccourci. Tests et compilation à confirmer ; moteurs neuronaux, captures et enveloppe de bureau à compléter. Voir GUIDE_INSTALLATION_INTEGRALE.md.

## Lots 07 D / 07 E — ergonomie avant compilation
- Décision utilisateur : suspendre la compilation EXE finale, qualifier d'abord ergonomie, mise en service et productions.
- Recette Windows précédente : téléchargements et dépendances réussis ; échec d'ouverture dû à l'exemple Podcast manquant (50111738151). Ressources corrigées dans le paquet.
- Navigation en sept univers, accueil professionnel, mission en trois étapes, mise en service lisible avec prévisualisation des échantillons, recette générale en tableau. Recette Chromium et FFmpeg réel à vérifier. Aucun EXE compilé dans cette branche, aucun clip neuronal réel. Voir GUIDE_ERGONOMIE_PRO.md.

## PED.01 — Studio pédagogique intelligent
- Recette ergonomique précédente réussie (50115967941), captures 17145352198.
- Huitième univers Pédagogie, import cours/modèle variable et références de classe, validation rubriques, fiche à phases actives, narration structurée, tuteur avec feedback et exercice suivant. Tests avec modèle simulé à vérifier.
- Aucun modèle institutionnel fourni ni capsule vidéo réelle. DOCX/PDF de sortie fidèles, mise en scène, exercices variés, espace apprenant exportable et dépôt général de pièces jointes restent à compléter. Aucun EXE compilé. Voir GUIDE_STUDIO_PEDAGOGIQUE.md.

## PED.02 — Scénarisation de classe
- Bibliothèque des modèles validés, storyboard déterministe avec temps de recherche, prise de notes et exercices, empreinte de fiche, validation et lot cinéma parlé sans réécriture. Code publié, tests à vérifier.
- Le lot cinéma ne constitue pas une capsule complète ; décors collectifs, gestes et montage de pauses restent à intégrer. Aucun EXE ni production neuronale réelle. Voir GUIDE_SCENARISATION_PEDAGOGIQUE.md.

## PED.03 — Capsules et exercices
- Tests PED.01 et PED.02 réussis (50119733476, 50121305626).
- Tableau à texte exact avec révélation progressive, montage d'une phase avec répliques cinéma validées et pauses, plans d'activité fournis ou mode illustré explicite, sous-titres et empreintes. Banque QCM/vrai-faux validée, feedback et progression. Tests à vérifier.
- Pas de génération de classe collective, de qualification neuronale, de diffusion autonome ou de compilation EXE. Voir GUIDE_CAPSULES_PEDAGOGIQUES.md.

## PED.04 — Décors et espace apprenant
- PED.03 : recette réussie (50122935387).
- Bibliothèque de salles multiangles, copie au projet, distribution secondaire et références de plans ; parcours local avec vidéos de toutes les phases, banque validée, exercices et tuteur, contrôle des empreintes et approbation humaine. Tests à vérifier.
- Pas de génération de classe collective, ambiance, gestes, éducateurs, diffusion réseau ou application apprenant autonome ; aucun EXE. Voir GUIDE_CLASSE_APPRENANT.md.

## PED.05 — Activités filmées et export
- Connecteur local classroom sur référence de scène fournie, soumission unique et validation du plan, quatre familles complémentaires, export ZIP HTML des parcours approuvés avec vidéos et corrections hors ligne. Tests à vérifier.
- Pas de moteur classroom réel qualifié, de composition automatique de scènes ni d'ambiance sonore, de tuteur embarqué ou d'EXE. Voir GUIDE_PEDAGOGIE_EXPORT.md.

## Règle rédactionnelle définitive — activités interactives
- L'élève est tutoyé dans les consignes, questions, indices, corrections, feedbacks et remédiations, en studio comme hors ligne. Impératif singulier. Le vouvoiement reste possible dans les espaces enseignants et les échanges collectifs de classe. Les citations originales restent inchangées. Les banques déjà validées doivent être relues et réapprouvées avant diffusion ; pas de réécriture silencieuse. Les réponses IA restent à contrôler. Aucun EXE.

## PED.06 consolidé — pièces, documents, ambiance et conformité
- PED.04 : tests réussis (50124453208). La branche parallèle PED.06 (c792f7e) contient des travaux distincts ; reprise sélective sur la branche tutoiement, sans écraser les sources ni dupliquer le lecteur.
- Dossier de mission et pièces complémentaires privées, état des livrables, export Word/PDF standard, remplissage de canevas DOCX annoté, ambiance importée sur les activités et grille de qualification humaine. Tests à confirmer.
- Le dossier ne transmet pas automatiquement toutes les pièces aux agents ; pas de PDF fidèle au canevas, de production neuronale réelle ou de compilation EXE. Voir GUIDE_PED06_CONSOLIDATION.md.

## PED.07 — Directeur pédagogique
- PED.06 consolidé : tests réussis (50128318438).
- Mission persistante sur projet neuf, pièces choisies, contexte documentaire local, analyse et validations, préparation storyboard + Word/PDF + deux banques, reprise et journal. Tests du lot à confirmer.
- Préproduction uniquement : pas de casting/film automatique, qualification réelle ni EXE. Voir GUIDE_DIRECTEUR_PEDAGOGIQUE.md.

## PED.07B — Régie pédagogique
- PED.07 directeur : recette 50130091521 réussie.
- Régie par phase, distribution et provenance des lots fixées, rattachement des plans collectifs approuvés, montage local, avis et publication conditionnelle. Reprise sans refaire les montages intacts, révision ciblée et conservation des versions. Tests nouveaux à confirmer.
- Calcul neuronal et validation visuelle restent dans les ateliers spécialisés. Aucun EXE. Voir GUIDE_REGIE_PEDAGOGIQUE.md.
