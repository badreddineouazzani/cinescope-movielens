"""Nettoyage du catalogue et des notes MovieLens avec Pandas."""

import pandas as pd

from data_science.storage import GENRES


def clean_movies(movies):
    movies = movies.dropna(subset=["movie_id", "title"]).copy()
    movies["title"] = movies["title"].str.strip()
    movies = movies.loc[movies["title"].ne("")].drop_duplicates("movie_id").copy()
    aliases = {"Children's": "Children", "Sci-Fi": "Sci_Fi", "Film-Noir": "Film_Noir",
               "(no genres listed)": "unknown"}
    movies["genres"] = movies["genres"].fillna("(no genres listed)").map(
        lambda value: " ".join(aliases.get(genre, genre) for genre in value.split("|"))
    )
    if not set(" ".join(movies["genres"]).split()).issubset(GENRES):
        raise ValueError("Genre MovieLens inconnu.")
    return movies[["movie_id", "title", "genres"]].sort_values("movie_id", ignore_index=True)


def clean_ratings(ratings, users, movies):
    ratings = ratings.dropna()
    ratings = ratings.loc[
        ratings["rating"].between(0.5, 5)
        & ratings["rating"].mul(2).mod(1).eq(0)
        & ratings["movie_id"].isin(movies["movie_id"])
        & ratings["user_id"].isin(users)
    ]
    ratings = (
        ratings.sort_values("timestamp", kind="stable")
        .drop_duplicates(["user_id", "movie_id"], keep="last")
        .copy()
    )
    return ratings.reset_index(drop=True)
