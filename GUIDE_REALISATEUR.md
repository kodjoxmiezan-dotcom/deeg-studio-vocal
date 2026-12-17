# Lot 04 B–D — réalisateur autonome, premier parcours multimodal

## Mise en route
Conserver l'installation Codex et faire un diff local avant fusion. Installer Ollama et télécharger un modèle local compatible avec les sorties structurées. Lancer Ollama sur 127.0.0.1:11434, sans fonctions cloud (OLLAMA_NO_CLOUD=1 lorsque pris en charge) et bloquer les connexions sortantes du moteur si l'exigence est zéro API. Installer SD-Turbo ou un profil ComfyUI image, et un profil musical compatible (ACE-Step 1.5 déjà fourni par le studio, sous réserve de validation des nœuds et poids). Les graphes ComfyUI sont du code de confiance ; exclure les nœuds API commerciaux et isoler les moteurs du réseau. Aucune installation de poids automatique.

Dans Réalisation autonome, détecter les modèles et profils, sélectionner le scénariste, les moteurs, la stratégie, la durée (5–120 s) et le chant ou instrumental. Décrire la mission. Les stratégies font 2/4/6 plans au maximum, pas trois garanties de qualité. Les estimations ne sont disponibles qu'après une mission comparable sur le même poste ; elles mesurent le temps actif du studio, pas le temps passé hors du studio entre deux reprises. Un premier benchmark contrôlé est encore nécessaire. Aucun coût API prévu dans ce pilote local ; ni l'électricité ni le coût du matériel ne sont comptés.

## Exécution
- Plan JSON vérifié (nombre de plans, paroles, continuité, prompts), avec deux appels de correction maximum après le premier scénario. Le critique est une invocation séparée du même modèle par défaut ; il lit le scénario, pas les images/sons. Un modèle distinct peut être passé au module ultérieurement via le paramètre critic, pas encore dans l'interface.
- Génération des images une par une, musique via le profil sélectionné, puis animation facultative à partir de chaque image via un profil vidéo ComfyUI comportant les bindings reference, prompt et duration. Le choix Clip illustré ne génère pas une animation neuronale. LTX/Wan ne sont pas fournis en tant que profils testés dans ce lot.
- Montage FFmpeg et contrôle des flux, durée, résolution et volume. Un nouveau rendu est tenté sur échec de contrôle ; les générations neuronales réussies sont réutilisées. Le chant utilise la voix du modèle musical ; ni les paroles chantées, ni le timbre, ni la synchronisation labiale, ni la fidélité visuelle des personnages ne sont encore qualifiés.
- Les étapes sont journalisées, les médias stockés par SHA-256. Si une soumission est incertaine, aucun nouvel envoi automatique ; vérifier la file. Après 120 secondes d'attente d'un job ComfyUI, la mission est enregistrée et peut être reprise sans recréer le job. L'ordonnanceur séquence les générations dans une mission ; il ne verrouille pas encore toutes les autres activités du GPU. Pas de service de fond ou de reprise automatique globale.
- Validation finale humaine à partir du fichier MP4. Les tests utilisent des réponses Ollama et moteurs neuronaux simulés et un véritable montage FFmpeg.

## Reste à faire
1. Raccordement et qualification effective ACE Music Flash, Remiqora, Mondo, Seed-VC/RVC et voix personnelle, Wan/LTX, Wan-Dancer et InfiniteTalk ; licences de chaque poids.
2. Catalogue vocal africain francophone avec consentement et contrôle de qualité, casting multi-personnages, continuité visuelle et vocale, dialogue et chant alignés.
3. Critiques indépendants multimodaux du produit final, transcription comparée aux paroles, synchronisation labiale, identité et corrections ciblées.
4. Benchmarks automatiques, gestion GPU globale, reprise autonome des tâches longues, API gratuites distantes à quota et politique zéro dépense (aucun fournisseur gratuit illimité garanti).
5. LOT 03 bis : timeline multipiste graphique, MLT/import OTIO ; LOT 05 collaboration Wi-Fi/Internet ; LOT 06 Windows, Android, macOS, iPhone, iPad, Linux, Web ; LOT 07 installation/signature/qualification réelle.
