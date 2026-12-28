"""K plus proches voisins (KNN) : classe les films selon leur ressemblance avec un film choisi.

Il n’y a pas d’entraînement : le modèle compare directement les caractéristiques des films.
Plus la distance est petite, plus les films se ressemblent.
"""
import numpy as np
import pandas as pd

# Poids de chaque critère dans la distance (total = 1). Le genre compte le plus.
GENRE_WEIGHT, YEAR_WEIGHT, RATING_WEIGHT, VOTES_WEIGHT = 0.60, 0.15, 0.15, 0.10

MAX_YEAR_GAP = 30     # au-delà de 30 ans d’écart, la distance d’année vaut 1
MAX_RATING_GAP = 4.5  # écart maximal entre deux notes (de 0,5 à 5)


def release_years(titles):
    """Extrait l’année à la fin du titre : « Toy Story (1995) » donne 1995."""
    return titles.str.extract(r"\((\d{4})\)(?:\s+\([^)]+\))*$", expand=False).astype(float)


def gap(values, reference, maximum):
    """Écart ramené entre 0 et 1. Une valeur inconnue donne 0,5, ni proche ni éloignée."""
    distance = np.minimum(np.abs(values - reference) / maximum, 1)
    return np.nan_to_num(distance, nan=0.5)


class MovieKNN:
    def __init__(self, movies, summary):
        self.movie_ids = pd.Index(movies["movie_id"])

        # Une colonne vrai/faux par genre. « unknown » n’est pas un vrai genre : on l’enlève.
        genres = movies["genres"].str.get_dummies(sep=" ").drop(columns="unknown", errors="ignore")
        self.genres = genres.to_numpy(dtype=bool)

        self.years = release_years(movies["title"]).to_numpy()
        summary = summary.reindex(self.movie_ids)
        self.ratings = summary["average"].to_numpy()
        # Le logarithme réduit l’écart entre un film à 100 votes et un film à 100 000 votes.
        self.votes = np.log1p(summary["votes"].fillna(0).to_numpy())

    def rank(self, movie_id, excluded=()):
        """Renvoie la distance de chaque film candidat, du plus proche au plus éloigné."""
        chosen = self.movie_ids.get_loc(movie_id)

        # Distance de Jaccard : 1 - (genres communs / genres présents dans l’un des deux films).
        common = (self.genres & self.genres[chosen]).sum(axis=1)
        either = (self.genres | self.genres[chosen]).sum(axis=1)
        genre_gap = 1 - common / np.maximum(either, 1)  # évite une division par zéro

        distance = (
            GENRE_WEIGHT * genre_gap
            + YEAR_WEIGHT * gap(self.years, self.years[chosen], MAX_YEAR_GAP)
            + RATING_WEIGHT * gap(self.ratings, self.ratings[chosen], MAX_RATING_GAP)
            + VOTES_WEIGHT * gap(self.votes, self.votes[chosen], self.votes.max())
        )

        # On garde seulement les films qui partagent au moins un genre avec le film choisi.
        candidates = pd.Series(distance, index=self.movie_ids)[common > 0]
        return candidates.drop([movie_id, *excluded], errors="ignore").sort_values(kind="stable")
