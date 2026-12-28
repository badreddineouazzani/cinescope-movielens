"""Lecture des fichiers MovieLens 32M préparés dans data/. Aucun accès réseau."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CHUNK_SIZE = 500_000  # nombre de notes lues à la fois, pour ne pas saturer la mémoire


def load_catalog():
    """Renvoie les films, le résumé des notes par film et les statistiques globales."""
    try:
        metadata = json.loads((DATA / "stats.json").read_text())
        movies = pd.read_csv(DATA / "movies.csv", keep_default_na=False)
        summary = pd.read_csv(DATA / "movie_summary.csv").set_index("movie_id")
    except FileNotFoundError as error:
        raise RuntimeError(
            "Données locales absentes. Exécutez python -m data_science.prepare data/raw/ml-32m.zip."
        ) from error
    if metadata["dataset"] != "MovieLens 32M":
        raise ValueError("Préparez MovieLens 32M avant de lancer l’application.")
    return movies, summary, metadata


def read_split(user_ids):
    """Renvoie les notes d’apprentissage et de test des utilisateurs demandés."""
    def read(name):
        chunks = pd.read_csv(DATA / f"{name}.csv", chunksize=CHUNK_SIZE, dtype={
            "user_id": "int32", "movie_id": "int32", "rating": "float32", "timestamp": "int64"})
        return pd.concat([chunk[chunk["user_id"].isin(user_ids)] for chunk in chunks],
                         ignore_index=True)
    return read("train"), read("test")
