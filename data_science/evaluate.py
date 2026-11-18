"""Precision@10 sur un échantillon reproductible de profils MovieLens 32M locaux."""
import argparse
import json

import numpy as np
import pandas as pd

from data_science.knn import MovieKNN
from data_science.storage import DATA, ROOT, load_catalog, read_split


def evaluate(sample_users=1000, random_seed=42):
    if sample_users < 1:
        raise ValueError("sample_users doit être positif.")
    movies, _, metadata = load_catalog()
    users = pd.read_csv(DATA / "user_activity.csv")["user_id"].to_numpy()
    sampled = np.sort(np.random.default_rng(random_seed).choice(
        users, size=min(sample_users, len(users)), replace=False))
    train, test = read_split(sampled)
    summary = pd.read_csv(DATA / "train_summary.csv").set_index("movie_id")
    recommender = MovieKNN(movies, summary)
    baseline = summary.loc[summary["votes"] >= 20].index
    history = train.groupby("user_id")["movie_id"].agg(set)
    seeds = (
        train.loc[train["rating"] >= 4]
        .sort_values(["rating", "timestamp", "movie_id"], ascending=[False, False, True])
        .drop_duplicates("user_id").set_index("user_id")["movie_id"]
    )
    results = []
    for user_id, rows in test.groupby("user_id"):
        relevant = set(rows.loc[rows["rating"] >= 4, "movie_id"])
        if user_id not in seeds.index or not relevant:
            continue
        seen = history.loc[user_id]
        neighbors = recommender.rank(seeds.loc[user_id], excluded=seen).index
        neighbors = neighbors[neighbors.isin(summary.index)]
        rankings = {
            "Top films (référence)": baseline.difference(seen, sort=False),
            "KNN multivarié": neighbors,
        }
        results.append({label: len(set(ids[:10]) & relevant) / 10 for label, ids in rankings.items()})
    if not results:
        raise ValueError("Aucun profil éligible dans cet échantillon.")
    metrics = pd.DataFrame(results).mean().rename("Precision@10").rename_axis("classement").reset_index()
    metrics["profils test"] = len(results)
    metrics.attrs["protocol"] = {
        "dataset": metadata["dataset"], "archive_md5": metadata["archive_md5"],
        "split": metadata["split"], "sampled_users": len(sampled),
        "eligible_users": len(results), "random_seed": random_seed,
        "training_ratings": metadata["train"], "test_ratings": metadata["test"],
        "relevant_rating": 4, "k": 10,
        "summary_source": "train_summary.csv : toutes les notes du jeu d’apprentissage uniquement",
    }
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-users", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    metrics = evaluate(args.sample_users, args.seed)
    destination = ROOT / "artifacts"
    destination.mkdir(exist_ok=True)
    metrics.to_csv(destination / "metriques_classement.csv", index=False)
    (destination / "evaluation_protocol.json").write_text(
        json.dumps(metrics.attrs["protocol"], indent=2, ensure_ascii=False) + "\n")
    print(metrics.to_string(index=False))
    print(json.dumps(metrics.attrs["protocol"], indent=2, ensure_ascii=False))
