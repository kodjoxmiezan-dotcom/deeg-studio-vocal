# ÉBOULÉ STUDIO — Enregistrements privés d'élèves

Ouvrir **Musique et voix → Voix d'élèves** dans le studio local mis à jour.
Importer le pack ZIP privé. Les fichiers d'origine et leurs équivalents WAV PCM
mono 24 kHz sont copiés sous `.voix-privees/enregistrements-eleves/`, hors Git,
hors archive publique de distribution et hors serveur Render. Ne jamais transférer
une archive de voix d'enfants vers le dépôt, un service de génération externe ou
la passerelle publique. Garder les copies sur un poste privé autorisé.
Le pack ZIP n'est pas chiffré : le conserver dans un emplacement privé.

Les noms et catégories sont modifiables et ne sont pas déduits du timbre ;
les choix sont Non renseigné / Fille / Garçon. Les noms sont des pseudonymes.
L'import vérifie le manifeste, les empreintes SHA-256 et le format WAV.
Réimporter le même pack conserve les noms, catégories et autorisations locales.

Les passages reçus peuvent être écoutés dans l'atelier. Pour réutiliser
l'enregistrement d'un enfant dans une production pédagogique, enregistrer
d'abord l'accord du représentant légal pour cet usage. Préparer le WAV puis
l'importer dans **Montage vidéo** ou **Multipiste**. La révocation retire
l'autorisation interne, sans effacer les copies déjà exportées. Le bouton de
préparation n'est pas un système DRM ; la lecture locale est toujours possible.
Il n'existe aucun raccordement de cette bibliothèque au clonage, au casting
neuronal, au conditionnement vocal ou à la génération de nouvelles paroles.
Pour créer de nouvelles répliques d'élèves, employer des voix synthétiques ou
des adultes autorisés interprétant des personnages scolaires. Une validation
d'usage et de qualité artistique demeure nécessaire.

Cette fonctionnalité concerne le studio local complet ; la passerelle Web
Render est un service de pilotage, et non un hébergement pour ces enregistrements.

## Séquences et distribution du scénario
Le pack peut apporter un référentiel de casting privé (titre, personnages,
identifiants et textes des répliques). Écouter chaque voix, puis associer le
personnage correspondant. L'affectation initiale n'est pas supposée.
Si le manifeste contient le champ facultatif `personnage` avec une attribution
explicite choisie par l'utilisateur, elle est importée directement. Un ancien
profil non attribué peut ainsi être complété à la réimportation : ses
découpages, son nom personnalisé et ses autorisations sont conservés.
Une attribution en conflit ou un autre référentiel existant est refusé ;
il faut résoudre le conflit manuellement. Aucun accord légal n'est importé.
Les propositions découpent l'enregistrement sur les pauses mesurées ; elles
ne constituent ni une transcription ni une détection des rires. Les intitulés
et bornes peuvent être modifiés, et de nouvelles séquences créées. Les types
de passage incluent parole, lecture/énumération, rire, hésitation et réaction
joyeuse. L'écoute humaine valide la catégorie. Pour associer une réplique de
la séance, la sélectionner seulement après avoir vérifié les paroles exactes.
L'autorisation de réutilisation du représentant légal s'applique également
aux extraits. Les passages sont découpés sans générer ou modifier la voix.
