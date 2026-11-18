# CinéScope · Movie Recommender

Plateforme académique **Big Data et Machine Learning** pour explorer **MovieLens 32M depuis les fichiers locaux**. Le projet reprend la préparation des données avec Pandas prévue dans la présentation initiale. Un troisième sprint couvre l’intégration de FastAPI et de React ainsi que la livraison.

## Lancement local sur macOS

Python 3.12 ou une version compatible avec les paquets épinglés et Node.js 22.12+ (LTS recommandé). Anaconda et Jupyter peuvent être réutilisés. Dans le dossier du projet :

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn api_service.api:app --host 127.0.0.1 --port 8765
```

Le dépôt inclut le catalogue et les résumés prêts à servir ; l’archive complète n’est pas nécessaire pour lancer le site. Pour refaire la préparation ou l’évaluation, conserver `data/raw/ml-32m.zip` sur le disque puis lancer `python -m data_science.prepare data/raw/ml-32m.zip`.

Ouvrir [la plateforme](http://127.0.0.1:8765/) ou [Swagger](http://127.0.0.1:8765/docs). Pour relancer les notebooks dans Jupyter, préparez d’abord les CSV et utilisez un noyau Python disposant des dépendances du projet et de Matplotlib.

## Architecture

`data/raw/ml-32m.zip → Pandas par blocs → CSV et statistiques locales → KNN (NumPy) → FastAPI → React`

L’archive complète et les fichiers officiels extraits sont conservés dans `data/raw/`. La préparation vérifie le checksum de l’archive et celui de chacun des quatre CSV officiels. Elle traite les 32 000 204 notes par blocs de 500 000 lignes, valide les demi-étoiles de 0,5 à 5 et les identifiants, puis conserve le dernier vote de chaque couple utilisateur-film.

Les exports `movies.csv`, `ratings.csv`, `train.csv` et `test.csv` sont locaux. MovieLens 32M ne fournit pas de split officiel : le pipeline réserve les 20 % de notes les plus récentes de chaque utilisateur au test, avec arrondi du nombre de notes d’apprentissage à l’entier inférieur. Les égalités de timestamp sont départagées par identifiant de film. `movie_summary.csv`, `train_summary.csv`, `user_activity.csv` et `stats.json` permettent de consulter les statistiques sans recharger les 32 millions de notes dans le serveur.

L’application charge uniquement le catalogue, les statistiques et les vecteurs KNN locaux. **Aucun téléchargement réseau ni repli vers MovieLens 100K n’a lieu au démarrage**, y compris si `VERCEL=1` est défini. Si les fichiers préparés manquent, le démarrage échoue avec la commande de préparation à exécuter. La source officielle est citée pour provenance, et ne sert pas au chargement de l’application : [GroupLens 32M](https://grouplens.org/datasets/movielens/32m/).

L’archive a déjà été téléchargée dans `data/raw/ml-32m.zip` sur ce poste. Elle fait environ 239 Mo (228 Mio). Conserver plusieurs Go libres pour la source extraite et les exports train/test. Seuls `data/movies.csv`, `data/movie_summary.csv`, `data/stats.json` et la notice originale `data/README.txt` sont versionnés. L’archive, les notes individuelles, les tags et les jeux train/test restent exclus de Git et du déploiement.

L’interface reprend le quadrillage clair et les accents indigo et jaune visibles dans Miro. Photo du cinéma en couverture. [Denise Jans sur Unsplash](https://unsplash.com/photos/a-theater-with-red-seats-and-a-projector-screen-k1bRs5Nvq4c).

## Organisation du dépôt

`frontend/` contient l’interface React. `api_service/` expose le catalogue et les recommandations via FastAPI. `data_science/` regroupe la préparation Pandas, le moteur KNN et son évaluation. Les données générées localement sont dans `data/`.

| Fichier | Rôle |
| --- | --- |
| [frontend/src/main.jsx](frontend/src/main.jsx) | Point d’entrée React et navigation |
| [frontend/src/components/Recommendations.jsx](frontend/src/components/Recommendations.jsx) | Résultats des recommandations |
| [frontend/src/components/MoviePicker.jsx](frontend/src/components/MoviePicker.jsx) | Recherche, chargement progressif au défilement et sélection clavier |
| [frontend/src/api.js](frontend/src/api.js) | Requêtes HTTP du frontend vers FastAPI |
| [api_service/api.py](api_service/api.py) | Routes FastAPI, validation des paramètres et réponses JSON |
| [api_service/recommendation_filters.py](api_service/recommendation_filters.py) | Filtrage des suggestions par genre et décennie avant la limite de résultats |
| [data_science/knn.py](data_science/knn.py) | K plus proches voisins selon le genre, l’année, la note et le nombre de votes |
| [data_science/prepare.py](data_science/prepare.py) | Vérification des checksums et préparation des CSV par blocs |
| [data_science/cleaning.py](data_science/cleaning.py) | Suppression des doublons, validation des notes et des identifiants |
| [data_science/storage.py](data_science/storage.py) | Lecture des tables locales et des profils sélectionnés pour le test |
| [data_science/evaluate.py](data_science/evaluate.py) | Calcul de Precision@10, réutilisable depuis Python et Jupyter |
| [notebooks/Sprint_1_Analyse.ipynb](notebooks/Sprint_1_Analyse.ipynb) | Exploration du catalogue et des notes |
| [notebooks/Sprint_2_Evaluation.ipynb](notebooks/Sprint_2_Evaluation.ipynb) | Présentation du protocole et des résultats du Sprint 2 |
| [docs/](docs/) | Rapport et backlog des sprints |

Pour développer avec le rechargement React, gardez FastAPI sur le port 8765 et lancez `npm --prefix frontend run dev` dans un deuxième terminal. Vite transmet les requêtes `/api` à FastAPI.

## Moteur de recommandation

Le serveur utilise **KNN (K plus proches voisins)**. Il compare les films qui partagent au moins un genre avec le titre choisi. La distance combine les genres (60 %), l’année de sortie (15 %), la note moyenne (15 %) et le nombre de votes (10 %). Le nombre de votes passe sur une échelle logarithmique pour atténuer les écarts entre les films. Le moteur renvoie jusqu’à dix voisins après application des filtres. L’évaluation figure dans [le rapport](docs/RAPPORT.md).

## Évaluation du Sprint 2

Le notebook appelle la fonction `evaluate()` du script Python et affiche ses résultats. Le calcul utilise le split chronologique local et compare la Precision@10 du KNN au classement Top films. Les moyennes et les votes viennent exclusivement de toutes les notes d’apprentissage. Par défaut, 1 000 utilisateurs sont tirés sans remise avec la graine 42, puis seuls les profils ayant un film apprécié dans l’apprentissage et dans le test sont évalués. Il s’agit d’une mesure sur cet échantillon, pas sur tous les utilisateurs de 32M.

Pour relancer le même calcul dans le terminal et actualiser `artifacts/metriques_classement.csv`, exécutez `python -m data_science.evaluate --sample-users 1000 --seed 42` après la préparation des CSV. Le protocole est enregistré dans `artifacts/evaluation_protocol.json`. Le nombre de profils peut être changé explicitement avec `--sample-users`.

## Parcours de démonstration

1. **Découvrir** — afficher les films les mieux notés et modifier le seuil de votes.
2. **Recommandations** — le champ de recherche commence vide. Parcourir les films affichables avec chargement progressif au défilement, ou filtrer par titre, sélectionner un film, puis afficher les films similaires. La liste charge 100 titres à la fois et limite les éléments rendus à la zone visible. Les requêtes précédentes sont annulées lors d’un changement de recherche, et les échecs peuvent être réessayés sans perdre les résultats déjà chargés. L’API `/api/movies` retourne `movies`, `total`, `offset` et `limit` ; sa limite maximale est 1 000 par page.
3. **Analyse** — consulter les chiffres du catalogue, la distribution des notes et les films les plus notés.

## Sprints et suivi

| Sprint | User Stories | Charge | SP |
| --- | --- | ---: | ---: |
| 1 · Données et Top 10 | US1 à US4, US6 | 14 h | 8 |
| 2 · Recommandations et évaluation | US7, US9, US11 | 10,5 h | 6 |
| 3 · Intégration FastAPI, React et livraison | US12 à US15 | 14 h | 10 |

Le plan de livraison réunit les 12 stories actives et leurs tâches. Les identifiants US reprennent la numérotation de la présentation. Le backlog d’origine conserve le plan initial des deux premiers sprints. [Plan de livraison](docs/sprints.json) · [Backlog d’origine](docs/BACKLOG.csv) · [Product Backlog Jira](https://um5-team-bdia2627.atlassian.net/issues/?jql=project%20%3D%20CINE%20AND%20issuetype%20%3D%20Story%20ORDER%20BY%20Rank%20ASC) · [Tableau de suivi Jira](https://um5-team-bdia2627.atlassian.net/jira/software/projects/CINE/boards/2?groupBy=subtask) · [Board Miro](https://miro.com/app/board/uXjVEO5AXXU=/).

## Déploiement Vercel et vérification

Vercel utilise les mêmes fichiers de catalogue et résumés locaux que l’application de développement. Ils sont inclus dans Git et dans l’envoi Vercel grâce aux exceptions de `.gitignore` et `.vercelignore`. Le build compile React avec `npm --prefix frontend ci && npm --prefix frontend run build`. L’entrée FastAPI est `api_service.api:app`, déclarée dans `pyproject.toml`. Aucun téléchargement de dataset n’a lieu pendant le build ou au démarrage.

Depuis le projet Vercel déjà lié, publier avec `vercel deploy --prod --skip-domain`, vérifier le site et `/api/stats`, puis promouvoir l’URL vérifiée avec `vercel promote URL`. Le volume complet des notes n’est pas envoyé à Vercel.

```bash
python -m unittest discover -s tests -p 'test_*.py'
python tests/smoke.py http://127.0.0.1:8765
```

Le test HTTP parcourt tous les films affichables, contrôle les demi-étoiles, les titres récents, les filtres, les recommandations et OpenAPI.

Les titres dont le nom affiché commence par un chiffre sont masqués dans le catalogue, les classements et les suggestions, à la demande de l’utilisateur. Les 87 585 titres originaux restent dans les fichiers locaux et dans le protocole scientifique. Le compteur « Films » de l’interface utilise `visible_movies` ; `movies` dans les statistiques reste le nombre de titres de la source. Les contrôles de genre et de décennie ont été retirés de l’interface des recommandations.
