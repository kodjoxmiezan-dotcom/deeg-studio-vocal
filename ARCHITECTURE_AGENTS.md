# Architecture agents — exigences permanentes

L'objectif est une mission en langage naturel, un choix de stratégie avant lancement, une exécution autonome, des contrôles indépendants et une seule validation finale. Aucune génération payante sans décision explicite. Internet autorisé ; ne jamais assimiler quota gratuit à gratuité illimitée. Un compte gratuit épuisé entraîne attente ou replanification locale, jamais facturation automatique. Les services et modèles doivent être vérifiés pour leurs conditions commerciales, la confidentialité et les quotas.

## État réel du premier pilote
- Missions IA : clip illustré sur images fournies et musique fournie ou instrumental classique local. Le brief est conservé, mais son interprétation créative par LLM reste à raccorder. Le graphe déterministe appelle réellement FFmpeg, le compositeur classique, le plan de montage, puis deux contrôles indépendants du fichier (flux, durée, dimensions, volume). Une reprise de rendu est prévue sur défaut technique ; aucun jugement artistique automatique ni validation labiale pour ce pilote.
- Le journal persiste sur disque. Les étapes réussies sont réutilisées à la reprise ; vérifier qu'aucune autre session ne tourne. Les images et l'audio sont conservés via SHA-256. La durée est estimée à partir des mesures des missions exécutées sur ce poste ; sans mesure, elle est déclarée inconnue. Les options actuelles changent l'animation et l'encodage, non le niveau de fidélité neuronale.
- Ma voix : capture micro/import, consentement explicite, dix secondes préparées localement, profil réutilisable dans la narration Chatterbox. Aucun enregistrement du propriétaire n'est fourni à ce jour ; la ressemblance et le chant restent non qualifiés. La référence n'est ni dans la bibliothèque publique ni dans Git. Retrait possible. Utiliser des références autorisées seulement.
- Les missions clip chanté avec ma voix et film multi-personnages sont bloquées avant génération tant que les adaptateurs manquent. Ne pas présenter le pilote comme un agent créatif général opérationnel.

## Registre des compétences et moteurs
| Compétence | Dépôt | Décision |
|---|---|---|
| Directeur/scénariste/critique | https://github.com/ollama/ollama | API locale JSON structurée, à raccorder ; LLM et licences à qualifier |
| Musique | https://github.com/ACE-Music/ACE-Step-1.5 | Profil ComfyUI déjà préparé, génération réelle et orchestration à qualifier |
| Musique rapide | https://github.com/ACE-Music/ACE-Music-V1-Flash | Skill AGENTS.md et moteur local ; licence communautaire des poids à vérifier |
| Studio musical | https://github.com/inikolax/remiqora | Réutiliser concepts et API plutôt que recopier interface ; GPU mutualisé |
| Chant à timbre personnel | https://github.com/Plachtaa/seed-vc | Priorité, conversion chantée ; GPL-3.0 et licences poids à examiner |
| Chant personnalisé | https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI | Alternative nécessitant entraînement et contrôle |
| Chant/parole | https://github.com/open-mmlab/Amphion | Vevo2 : recherche, restrictions des poids à lever avant usage commercial |
| Animation image→vidéo | https://github.com/Wan-Video/Wan2.2 | Qualifier I2V, S2V et continuité |
| Danse | https://github.com/Wan-Video/Wan-Dancer | Qualifier danse sur musique |
| Visages parlants | https://github.com/MeiGen-AI/InfiniteTalk | Tester dialogues, durée, mémoire GPU |
| Orchestration clip | https://github.com/hodgemann/mondo-music-video | Priorité, skill et MCP ; conserver moteur local et désactiver génération facturable |
| Orchestration modèles | https://github.com/Comfy-Org/ComfyUI | Connecteur existant ; profils vidéo à qualifier |
| Français accents africains | https://huggingface.co/hypaai/Hypa-Orpheus-3b-TTS-VC | Pilote de voix et licences à vérifier ; créer catalogue de voix autorisées |
| Langues africaines | https://github.com/AfriSpeech/africa-tts | Complément ; ne pas assimiler langues africaines et accents francophones ; restrictions commerciales possibles |
| Séparation/montage/transcription | Demucs, FFmpeg, Faster-Whisper | Connecteurs existants, qualification modèles réels à terminer |

## Prochaines étapes
1. Planificateur LLM local, contrat de mission structuré, agents dynamiques, registre des skills signés et autorisés ; aucune commande arbitraire par les agents.
2. Mesures par moteur, durée, résolution, VRAM ; ordonnancement GPU exclusif si nécessaire, CPU en parallèle, cache, réemploi des plans, estimation par chemin critique avec intervalles et limites de quota.
3. Musique ACE-Step/Flash et Mondo ; Seed-VC/RVC sur voix personnelle autorisée, isolation de voix et mixage. Vérifier paroles, timbre, tonalité, synchronisation, niveaux.
4. Vidéo I2V et personnages récurrents, fiches d'identité visuelle et vocale, découpage de plans, dialogues séparés, lipsync par personnage et plans de coupe si nécessaire ; Wan/LTX/InfiniteTalk/Wan-Dancer et Mondo.
5. Conseil de qualification indépendant : tests objectifs et juges multimodaux distincts, contrôle français et accents, synchronisation audio/vidéo, stabilité identité, conformité au brief, boucle bornée de correction, rapport des défauts non résolus.
6. Bibliothèque de voix africaines francophones consenties : diversité hommes/femmes, pays et âges adultes, écoute et qualité, droits et licence, enregistrement préférentiel et révocation. Pas de catalogue prétendument disponible avant acquisition.
7. Timeline multipiste graphique et MLT, collaboration réseau authentifiée, distribution Windows EXE, Android APK, Mac DMG, iPhone/iPad, Linux et Web ; clients légers déportant les modèles lourds.
