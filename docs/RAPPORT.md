# Rapport technique · Movie Recommender

**Chaymae Tajry et Said Belyamani**
**Encadrement** Mme Fatima Gueroute

## Objectif

Aider un utilisateur à découvrir des films à partir d’un titre choisi. Le premier sprint fournit le classement de référence et l’analyse des données. Le second ajoute le moteur de recommandation et son évaluation.

## Sprint 1 · Préparation et classement

MovieLens 32M contient 32 000 204 notes sur 87 585 films, données par 200 948 utilisateurs. L’archive officielle complète est conservée dans `data/raw/ml-32m.zip`, avec les CSV d’origine extraits dans `data/raw/ml-32m/`. Les checksums de l’archive et des quatre fichiers officiels ont été vérifiés.

Le pipeline Pandas travaille par blocs de 500 000 lignes, en gardant chaque utilisateur entier aux frontières de blocs. Il contrôle les identifiants, conserve les notes de 0,5 à 5 par demi-étoiles et le dernier vote de chaque couple utilisateur-film. Aucun vote n’a été supprimé sur cette archive. Les genres textuels sont normalisés pour les filtres existants, y compris IMAX ; l’indicateur « genre inconnu » est écarté du moteur. Les fichiers de données et les résumés statistiques sont locaux. Le Top 10 utilise un seuil de 20 votes par défaut.

## Sprint 2 · Recommandations et évaluation

KNN classe les films qui partagent au moins un genre avec le titre choisi. La distance pondère quatre écarts normalisés. Les genres comptent pour 60 % (distance de Jaccard), l’année pour 15 % (écart de 30 ans plafonné), la note moyenne pour 15 % (écart maximal de 4,5 entre 0,5 et 5) et le nombre de votes pour 10 % (échelle logarithmique). Pour une année ou une note inconnue, le terme correspondant prend la valeur intermédiaire de 0,5. Le film choisi est exclu et les filtres s’appliquent avant de sélectionner jusqu’à dix voisins. Les poids ont été choisis pour donner la priorité aux genres.

32M ne fournit pas le découpage officiel de 100K. Le projet effectue un split chronologique par utilisateur : les premiers 80 % de notes, arrondis à l’entier inférieur, alimentent l’apprentissage et les dernières notes alimentent le test. Les égalités de timestamp sont départagées par identifiant de film. Cela produit 25 520 897 notes d’apprentissage et 6 479 307 notes de test, sans couple utilisateur-film partagé.

L’évaluation tire 1 000 utilisateurs sans remise avec la graine 42. Parmi eux, 975 ont au moins un titre apprécié (note ≥ 4) dans l’apprentissage et dans le test. Pour ces profils, le moteur choisit un film apprécié dans l’apprentissage puis mesure la part des dix suggestions qui figurent dans les films appréciés du test. Les films déjà vus et les films sans note d’apprentissage sont exclus des candidats. KNN utilise les moyennes et les nombres de votes calculés sur toutes les notes d’apprentissage, exclusivement. Le classement Top films utilise ce même jeu et ces mêmes profils.

| Classement | Precision@10 |
| --- | ---: |
| Top films (référence) | 0,995 % |
| KNN multivarié | 1,518 % |

Ces résultats portent uniquement sur les 975 profils éligibles de l’échantillon. Le KNN dépasse le classement de référence sur cet échantillon. Les scores ne sont pas directement comparables à ceux de 100K, car le catalogue et le découpage ont changé. Les films sans note de test ne sont pas comptés comme pertinents ; une absence de note ne prouve pas qu’un film déplaît. Le protocole exact est enregistré dans `artifacts/evaluation_protocol.json`.

## Sprint 3 · Intégration FastAPI, React et livraison

La préparation lit la copie locale par blocs. FastAPI charge seulement le catalogue et les résumés locaux ; il ne charge pas les 32 millions de notes en mémoire et ne télécharge aucune archive, même si une variable d’environnement Vercel est présente. Les données manquantes provoquent un message indiquant la commande de préparation, sans repli réseau. FastAPI charge les vecteurs de genres au démarrage et calcule les voisins à la demande.

React présente le catalogue avec chargement progressif de 100 films à chaque arrivée en bas de la liste, recherche par titre et compte total des résultats. La liste ne rend que les lignes proches de la zone visible, et conserve le choix courant lors des chargements supplémentaires. Le champ commence vide et le choix du film reste manuel. Les contrôles de filtre ont été retirés de cette page. Les titres commençant par un chiffre sont masqués dans le catalogue et les résultats, tandis que la source locale et l’évaluation scientifique conservent tous les films. Les dix niveaux de note de 0,5 à 5 sont représentés dans l’analyse. Les tests locaux vérifient les parcours et les réponses de l’API. Le déploiement Vercel embarque uniquement le catalogue, les statistiques pré-calculées et la notice MovieLens ; l’archive et les notes individuelles restent locales.

## Reproduction

Exécuter `python -m data_science.prepare data/raw/ml-32m.zip` puis `python -m data_science.evaluate --sample-users 1000 --seed 42`. Le script enregistre la comparaison dans `artifacts/metriques_classement.csv` et le protocole dans `artifacts/evaluation_protocol.json`. Les notebooks réutilisent les données et les résumés locaux sans téléchargement.

Source des données. [GroupLens, MovieLens 32M](https://grouplens.org/datasets/movielens/32m/). Le split temporel est créé par ce projet. [Harper et Konstan, 2015](https://doi.org/10.1145/2827872).
