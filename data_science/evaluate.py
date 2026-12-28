"""Precision@10 du KNN et du Top films sur un échantillon d’utilisateurs (US9).

Precision@10 = nombre de films appréciés parmi les 10 proposés, divisé par 10.
"""
import argparse
import json

import numpy as np
import pandas as pd

from data_science.knn import MovieKNN
from data_science.storage import DATA, ROOT, load_catalog, read_split

K = 10          # nombre de films proposés
LIKED = 4       # une note de 4 ou plus veut dire que le film a plu
MIN_VOTES = 20  # seuil du Top films


def favourite_movies(train):
    """Film préféré de chaque utilisateur : la meilleure note, puis la plus récente."""
    return (
        train[train["rating"] >= LIKED]
        .sort_values(["rating", "timestamp", "movie_id"], ascending=[False, False, True])
        .drop_duplicates("user_id").set_index("user_id")["movie_id"]
    )


def evaluate(sample_users=1000, random_seed=42):
    """Compare les deux classements sur les mêmes utilisateurs. La graine rend le tirage reproductible."""
    if sample_users < 1:
        raise ValueError("sample_users doit être positif.")
    movies, _, metadata = load_catalog()
    users = pd.read_csv(DATA / "user_activity.csv")["user_id"].to_numpy()
    sample = np.random.default_rng(random_seed).choice(
        users, size=min(sample_users, len(users)), replace=False)
    train, test = read_split(sample)

    # Les moyennes viennent de l’apprentissage seul, sinon le modèle verrait les réponses du test.
    summary = pd.read_csv(DATA / "train_summary.csv").set_index("movie_id")
    recommender = MovieKNN(movies, summary)
    top_films = summary.index[summary["votes"] >= MIN_VOTES]

    favourites = favourite_movies(train)
    seen_movies = train.groupby("user_id")["movie_id"].agg(set)
    scores = []
    for user_id, ratings in test.groupby("user_id"):
        liked = set(ratings.loc[ratings["rating"] >= LIKED, "movie_id"])
        if user_id not in favourites.index or not liked:
            continue  # sans film apprécié des deux côtés, le profil ne peut pas être évalué
        seen = seen_movies[user_id]
        neighbors = recommender.rank(favourites[user_id], excluded=seen).index
        proposals = {
            "Top films (référence)": top_films[~top_films.isin(seen)],
            "KNN multivarié": neighbors[neighbors.isin(summary.index)],
        }
        scores.append({name: len(liked.intersection(ids[:K])) / K for name, ids in proposals.items()})
    if not scores:
        raise ValueError("Aucun profil éligible dans cet échantillon.")

    metrics = pd.DataFrame(scores).mean().rename("Precision@10").rename_axis("classement").reset_index()
    metrics["profils test"] = len(scores)
    metrics.attrs["protocol"] = {
        "dataset": metadata["dataset"], "archive_md5": metadata["archive_md5"],
        "split": metadata["split"], "sampled_users": len(sample),
        "eligible_users": len(scores), "random_seed": random_seed,
        "training_ratings": metadata["train"], "test_ratings": metadata["test"],
        "relevant_rating": LIKED, "k": K,
        "summary_source": "train_summary.csv : toutes les notes du jeu d’apprentissage uniquement",
    }
    return metrics


def save(metrics, folder=ROOT / "artifacts"):
    """Enregistre les scores et le protocole qui permet de les reproduire."""
    folder.mkdir(exist_ok=True)
    metrics.to_csv(folder / "metriques_classement.csv", index=False)
    protocol = json.dumps(metrics.attrs["protocol"], indent=2, ensure_ascii=False)
    (folder / "evaluation_protocol.json").write_text(protocol + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calcule Precision@10.")
    parser.add_argument("--sample-users", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    results = evaluate(args.sample_users, args.seed)
    save(results)
    print(results.to_string(index=False))
