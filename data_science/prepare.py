"""Prépare MovieLens 32M à partir de l’archive locale, sans accès réseau.

Étapes : vérifier l’archive, nettoyer les films et les notes, séparer
apprentissage et test, puis écrire les CSV et les statistiques dans data/.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pandas as pd

from data_science.cleaning import clean_movies, clean_ratings
from data_science.storage import CHUNK_SIZE, DATA

# Empreintes officielles : elles prouvent que les fichiers sont complets et non modifiés.
ARCHIVE_MD5 = "d472be332d4daa821edc399621853b57"
CHECKSUMS = {
    "links.csv": "8f033867bcb4e6be8792b21468b4fa6e",
    "movies.csv": "0df90835c19151f9d819d0822e190797",
    "ratings.csv": "cf12b74f9ad4b94a011f079e26d4270a",
    "tags.csv": "963bf4fa4de6b8901868fddd3eb54567",
}


def check_md5(path, expected):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "md5").hexdigest() != expected:
            raise ValueError(f"Checksum incorrect : {path.name}")
    print(f"Checksum vérifié : {path.name}", flush=True)


def extract(archive_path, folder):
    """Extrait les fichiers officiels et contrôle leur empreinte."""
    check_md5(archive_path, ARCHIVE_MD5)
    with ZipFile(archive_path) as archive:
        available = archive.namelist()
        for name in [*CHECKSUMS, "README.txt", "checksums.txt"]:
            if name in CHECKSUMS or f"ml-32m/{name}" in available:
                with archive.open(f"ml-32m/{name}") as source, (folder / name).open("wb") as target:
                    shutil.copyfileobj(source, target)
    for name, expected in CHECKSUMS.items():
        check_md5(folder / name, expected)


def user_batches(source, chunksize):
    """Lit les notes par blocs sans jamais couper un utilisateur en deux.

    Le dernier utilisateur d’un bloc est peut-être incomplet : ses notes sont
    mises de côté et ajoutées au bloc suivant.
    """
    waiting = None
    previous_user = 0
    chunks = pd.read_csv(source, chunksize=chunksize, dtype={
        "userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
    for chunk in chunks:
        chunk = chunk.rename(columns={"userId": "user_id", "movieId": "movie_id"})
        if waiting is not None:
            chunk = pd.concat([waiting, chunk], ignore_index=True)
        users = chunk["user_id"]
        if not users.is_monotonic_increasing or users.iloc[0] < previous_user:
            raise ValueError("Le fichier officiel doit être trié par utilisateur.")
        previous_user = users.iloc[-1]
        waiting = chunk[users == previous_user]
        complete = chunk[users != previous_user]
        if not complete.empty:
            yield complete
    if waiting is not None:
        yield waiting


def chronological_split(ratings):
    """Pour chaque utilisateur : 80 % des notes les plus anciennes pour l’apprentissage, le reste pour le test."""
    ordered = ratings.sort_values(["user_id", "timestamp", "movie_id"], kind="stable")
    by_user = ordered.groupby("user_id", sort=False)
    train_size = (by_user["movie_id"].transform("size") * 0.8).astype(int).clip(lower=1)
    in_train = by_user.cumcount() < train_size
    return ordered[in_train], ordered[~in_train]


class MovieTotals:
    """Additionne les notes et les votes de chaque film, bloc après bloc."""

    def __init__(self, movie_ids):
        self.movie_ids = movie_ids
        self.sums = np.zeros(movie_ids.max() + 1)
        self.votes = np.zeros(movie_ids.max() + 1, dtype=np.int64)

    def add(self, ratings):
        size = len(self.sums)
        self.sums += np.bincount(ratings["movie_id"], weights=ratings["rating"], minlength=size)
        self.votes += np.bincount(ratings["movie_id"], minlength=size)

    def summary(self):
        """Note moyenne et votes par film, des mieux notés aux moins bien notés."""
        ids = self.movie_ids[self.votes[self.movie_ids] > 0]
        table = pd.DataFrame({"movie_id": ids, "average": self.sums[ids] / self.votes[ids],
                              "votes": self.votes[ids]})
        return table.sort_values(["average", "votes", "movie_id"], ascending=[False, False, True])


def prepare_ratings(source, movies, folder, chunksize):
    """Nettoie et sépare les notes, écrit les CSV et renvoie les compteurs."""
    movie_ids = movies["movie_id"].to_numpy()
    all_totals, train_totals = MovieTotals(movie_ids), MovieTotals(movie_ids)
    counts = {"ratings": 0, "train": 0, "test": 0}
    distribution = np.zeros(11, dtype=np.int64)  # une case par demi-étoile, de 0 à 5
    activity = []
    removed = 0

    for batch in user_batches(source, chunksize):
        ratings = clean_ratings(batch, movies)
        train, test = chronological_split(ratings)
        for name, table in {"ratings": ratings, "train": train, "test": test}.items():
            table.to_csv(folder / f"{name}.csv", mode="a", index=False, header=counts[name] == 0,
                         columns=["user_id", "movie_id", "rating", "timestamp"])
            counts[name] += len(table)
        all_totals.add(ratings)
        train_totals.add(train)
        distribution += np.bincount((ratings["rating"] * 2).astype(int), minlength=11)
        activity.append(ratings.groupby("user_id").size().rename("votes"))
        removed += len(batch) - len(ratings)
        print(f"Préparées : {counts['ratings']:,} notes", flush=True)

    # train_summary.csv sert à l’évaluation : il ne contient aucune information du test.
    all_totals.summary().to_csv(folder / "movie_summary.csv", index=False)
    train_totals.summary().to_csv(folder / "train_summary.csv", index=False)
    users = pd.concat(activity).rename_axis("user_id").reset_index()
    users.to_csv(folder / "user_activity.csv", index=False)
    return {
        **counts, "users": len(users), "removed_ratings": removed,
        "distribution": [{"rating": index / 2, "count": int(distribution[index])}
                         for index in range(1, 11)],
    }


def prepare(archive_path, chunksize=CHUNK_SIZE):
    """Lance toute la préparation. data/ n’est modifié que si chaque étape a réussi."""
    raw_folder = DATA / "raw" / "ml-32m"
    raw_folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATA) as temporary:
        folder = Path(temporary)
        raw = folder / "raw"
        raw.mkdir()
        extract(archive_path, raw)

        movies = clean_movies(pd.read_csv(raw / "movies.csv", keep_default_na=False)
                              .rename(columns={"movieId": "movie_id"}))
        movies.to_csv(folder / "movies.csv", index=False)
        counts = prepare_ratings(raw / "ratings.csv", movies, folder, chunksize)

        metadata = {
            "dataset": "MovieLens 32M", "movies": len(movies), "ratings": counts["ratings"],
            "users": counts["users"], "train": counts["train"], "test": counts["test"],
            "removed_ratings": counts["removed_ratings"], "archive_md5": ARCHIVE_MD5,
            "split": "80/20 chronologique par utilisateur (timestamp, movie_id pour départager les égalités)",
            "distribution": counts["distribution"],
        }
        for path in raw.iterdir():
            path.replace(raw_folder / path.name)
        for path in folder.glob("*.csv"):
            path.replace(DATA / path.name)
        # stats.json en dernier : l’application le lit pour vérifier que les données sont prêtes.
        (DATA / "stats.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prépare MovieLens 32M depuis l’archive locale.")
    parser.add_argument("archive", type=Path, nargs="?", default=DATA / "raw" / "ml-32m.zip")
    print(json.dumps(prepare(parser.parse_args().archive.expanduser().resolve()), indent=2))
