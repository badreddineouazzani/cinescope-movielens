"""Lecture exclusive des fichiers MovieLens 32M préparés sur le disque local."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
GENRES = [
    "unknown", "Action", "Adventure", "Animation", "Children", "Comedy",
    "Crime", "Documentary", "Drama", "Fantasy", "Film_Noir", "Horror",
    "Musical", "Mystery", "Romance", "Sci_Fi", "Thriller", "War", "Western", "IMAX",
]
RATING_DTYPES = {"user_id": "int32", "movie_id": "int32", "rating": "float32", "timestamp": "int64"}


def release_years(titles):
    years = titles.str.extract(r"\((\d{4})\)(?:\s+\([^)]+\))*$", expand=False)
    return years.astype("Int64")


def load_catalog():
    try:
        metadata = json.loads((DATA / "stats.json").read_text())
        if metadata["dataset"] != "MovieLens 32M":
            raise ValueError("Préparez MovieLens 32M avant de lancer l’application.")
        movies = pd.read_csv(DATA / "movies.csv", keep_default_na=False)
        summary = pd.read_csv(DATA / "movie_summary.csv").set_index("movie_id")
    except FileNotFoundError as error:
        raise RuntimeError(
            "Données locales absentes. Exécutez python -m data_science.prepare data/raw/ml-32m.zip."
        ) from error
    return movies.sort_values("movie_id", ignore_index=True), summary, metadata


def iter_ratings(name="ratings", *, chunksize=500_000):
    return pd.read_csv(DATA / f"{name}.csv", dtype=RATING_DTYPES, chunksize=chunksize)


def load():
    """Chargement intégral explicite, réservé aux analyses disposant d’assez de RAM."""
    movies, _, _ = load_catalog()
    return movies, pd.read_csv(DATA / "ratings.csv", dtype=RATING_DTYPES)


def read_split(user_ids):
    """Charge uniquement les profils demandés, sans matérialiser les 32M notes en RAM."""
    tables = []
    for name in ("train", "test"):
        parts = [chunk.loc[chunk["user_id"].isin(user_ids)] for chunk in iter_ratings(name)]
        tables.append(pd.concat(parts, ignore_index=True))
    return tuple(tables)
