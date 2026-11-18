"""Prépare MovieLens 32M depuis une archive locale, sans accès réseau."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pandas as pd

from data_science.cleaning import clean_movies, clean_ratings
from data_science.storage import DATA

CHECKSUMS = {
    "links.csv": "8f033867bcb4e6be8792b21468b4fa6e",
    "movies.csv": "0df90835c19151f9d819d0822e190797",
    "ratings.csv": "cf12b74f9ad4b94a011f079e26d4270a",
    "tags.csv": "963bf4fa4de6b8901868fddd3eb54567",
}
ARCHIVE_MD5 = "d472be332d4daa821edc399621853b57"


def user_batches(source, chunksize):
    """Garde un utilisateur entier, même à cheval sur deux blocs du CSV officiel."""
    carry = None
    previous_user = 0
    reader = pd.read_csv(source, chunksize=chunksize, dtype={
        "userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64",
    })
    for chunk in reader:
        chunk = chunk.rename(columns={"userId": "user_id", "movieId": "movie_id"})
        if carry is not None:
            chunk = pd.concat([carry, chunk], ignore_index=True)
        if not chunk["user_id"].is_monotonic_increasing or chunk["user_id"].iloc[0] < previous_user:
            raise ValueError("Le fichier officiel doit être trié par utilisateur.")
        last = chunk["user_id"].iloc[-1]
        complete = chunk.loc[chunk["user_id"].ne(last)]
        carry = chunk.loc[chunk["user_id"].eq(last)]
        previous_user = last
        if not complete.empty:
            yield complete
    if carry is not None and not carry.empty:
        yield carry


def chronological_split(ratings):
    ordered = ratings.sort_values(["user_id", "timestamp", "movie_id"], kind="stable")
    groups = ordered.groupby("user_id", sort=False)
    cutoffs = (groups["movie_id"].transform("size") * 0.8).astype(int).clip(lower=1)
    training = groups.cumcount() < cutoffs
    return ordered.loc[training], ordered.loc[~training]


def prepare(archive_path, chunksize=500_000):
    if chunksize < 1:
        raise ValueError("chunksize doit être positif.")
    with archive_path.open("rb") as source:
        checksum = hashlib.file_digest(source, "md5").hexdigest()
    if checksum != ARCHIVE_MD5:
        raise ValueError("Le checksum de l’archive ne correspond pas à MovieLens 32M officiel.")
    DATA.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATA) as temporary, ZipFile(archive_path) as archive:
        staging = Path(temporary)
        raw = staging / "ml-32m"
        raw.mkdir()
        for name, expected in CHECKSUMS.items():
            digest = hashlib.md5()
            with archive.open(f"ml-32m/{name}") as source, (raw / name).open("wb") as target:
                while block := source.read(1024 * 1024):
                    target.write(block)
                    digest.update(block)
            if digest.hexdigest() != expected:
                raise ValueError(f"Checksum incorrect : {name}")
            print(f"Checksum vérifié : {name}", flush=True)
        for name in ("README.txt", "checksums.txt"):
            member = f"ml-32m/{name}"
            if member in archive.namelist():
                (raw / name).write_bytes(archive.read(member))

        movies = clean_movies(pd.read_csv(raw / "movies.csv", keep_default_na=False).rename(
            columns={"movieId": "movie_id"}))
        movies.to_csv(staging / "movies.csv", index=False)
        movie_ids = movies["movie_id"].to_numpy()
        sums = np.zeros(movie_ids.max() + 1, dtype=float)
        votes = np.zeros_like(sums, dtype=np.int64)
        train_sums, train_votes = sums.copy(), votes.copy()
        distribution = np.zeros(11, dtype=np.int64)
        activity = []
        totals = {"ratings": 0, "train": 0, "test": 0}
        removed = 0
        for batch in user_batches(raw / "ratings.csv", chunksize):
            ratings = clean_ratings(batch, batch["user_id"].unique(), movies)
            removed += len(batch) - len(ratings)
            train, test = chronological_split(ratings)
            for name, table in (("ratings", ratings), ("train", train), ("test", test)):
                table.to_csv(staging / f"{name}.csv", mode="a", index=False,
                             header=totals[name] == 0, columns=["user_id", "movie_id", "rating", "timestamp"])
                totals[name] += len(table)
            for table, totals_array, counts_array in ((ratings, sums, votes), (train, train_sums, train_votes)):
                ids = table["movie_id"].to_numpy()
                totals_array += np.bincount(ids, weights=table["rating"], minlength=len(sums))
                counts_array += np.bincount(ids, minlength=len(sums))
            distribution += np.bincount((ratings["rating"] * 2).astype(int), minlength=11)
            activity.append(ratings.groupby("user_id").size().rename("votes"))
            print(f"Préparées : {totals['ratings']:,} notes", flush=True)

        for name, total, count in (("movie_summary", sums, votes), ("train_summary", train_sums, train_votes)):
            ids = movie_ids[count[movie_ids] > 0]
            summary = pd.DataFrame({"movie_id": ids, "average": total[ids] / count[ids], "votes": count[ids]})
            summary.sort_values(["average", "votes", "movie_id"], ascending=[False, False, True]).to_csv(
                staging / f"{name}.csv", index=False)
        users = pd.concat(activity).rename_axis("user_id").reset_index()
        if users["user_id"].duplicated().any():
            raise ValueError("Un utilisateur a été traité plusieurs fois.")
        users.to_csv(staging / "user_activity.csv", index=False)
        metadata = {
            "dataset": "MovieLens 32M", "movies": len(movies), "ratings": totals["ratings"],
            "users": len(users), "train": totals["train"], "test": totals["test"],
            "removed_ratings": removed, "archive_md5": checksum,
            "split": "80/20 chronologique par utilisateur (timestamp, movie_id pour départager les égalités)",
            "distribution": [{"rating": index / 2, "count": int(distribution[index])} for index in range(1, 11)],
        }
        (staging / "stats.json").write_text(json.dumps(metadata, indent=2) + "\n")
        raw_destination = DATA / "raw" / "ml-32m"
        raw_destination.mkdir(parents=True, exist_ok=True)
        for path in raw.iterdir():
            path.replace(raw_destination / path.name)
        for path in staging.glob("*.csv"):
            path.replace(DATA / path.name)
        (staging / "stats.json").replace(DATA / "stats.json")
        print(json.dumps(metadata, indent=2), flush=True)
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", default=DATA / "raw" / "ml-32m.zip")
    parser.add_argument("--chunksize", type=int, default=500_000)
    args = parser.parse_args()
    prepare(args.archive.expanduser().resolve(), args.chunksize)
