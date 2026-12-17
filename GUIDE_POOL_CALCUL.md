# LOT 04 G.3 — Pool privé de calcul image

Le nouveau pool répartit des générations d'images indépendantes sur un maximum de huit serveurs privés déjà installés. Il ne distribue pas un même modèle entre plusieurs GPU. Le moteur privé SD-Turbo existant reste inchangé. Chaque serveur doit disposer de son modèle, d'un GPU compatible et d'un accès HTTPS authentifié (HTTP uniquement en boucle locale). Ne pas exposer directement le worker HTTP ; utiliser un réseau privé et un proxy TLS correctement configuré.

## Configuration
Créer hors du dépôt un fichier JSON privé de la forme :
```json
[
  {"name":"Machine A","url":"https://gpu-a.example.invalid","token":"REMPLACER_PAR_UN_JETON_PRIVE_DE_32_CARACTERES_MINIMUM"},
  {"name":"Machine B","url":"https://gpu-b.example.invalid","token":"REMPLACER_PAR_UN_AUTRE_JETON_PRIVE_DE_32_CARACTERES_MINIMUM"}
]
```
Configurer EBOULE_POOL_CONFIG avec le chemin de ce fichier. Ne pas copier les secrets dans Git. Les adresses sont fournies par l'administrateur, pas par le LLM. Pas de recherche automatique sur le réseau. Les certificats HTTPS sont vérifiés selon le magasin de confiance du client.

Dans Calcul distribué, autoriser le diagnostic, consulter les serveurs configurés et envoyer une liste de descriptions. Dans Réalisation autonome, sélectionner Pool GPU privé pour répartir les images du scénario ; le consentement autorise explicitement l'envoi des descriptions. Les références vocales et portraits ne sont pas envoyés par ce mécanisme. Les descriptions peuvent néanmoins être confidentielles : choisir des machines de confiance. Les autres étapes restent sur leurs moteurs locaux configurés. Aucun fournisseur commercial activé.

Une réservation SQLite empêche les demandes simultanées du pool vers un même endpoint depuis cette installation. Elle ne bloque pas les autres clients ou les ateliers manuels. Éviter les alias multiples d'une même machine. Les serveurs disponibles sont classés par moyenne de temps observée (historique non normalisé par complexité) ; un thread par serveur répartit les images en tourniquet, sans prédiction de durée garantie. Une erreur laisse la réservation incertaine, sans renvoi automatique. En cas de redémarrage brutal, vérifier l'arrêt du processus et du calcul avant récupération puis libération. Les résultats partiels restent locaux ; le lot créatif incomplet ne se relance pas automatiquement. Aucun verrou global CPU/GPU entre ateliers.

## Tests et reste à faire
Deux vrais serveurs HTTP en boucle locale, exécution concurrente vérifiée par barrière, PNG de test et mesure de durée, contrôle du consentement, réservations et refus des doubles calculs. Les GPU et modèles sont simulés dans ces tests. Pas de qualification de machines physiques distantes, ni de calcul distribué audio/vidéo, ni de ressources CPU parallèles générales. Les lots 05 C (coédition, permissions par projet), 04 H (fournisseurs gratuits), 06/07 (clients et installation) restent ouverts. Le code n'est pas fusionné dans main ; comparer d'abord avec Codex local.