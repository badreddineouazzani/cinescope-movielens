"""Catalogue gardé en mémoire par l’API : films, statistiques et moteur KNN."""
import re

from data_science.knn import MovieKNN
from data_science.storage import load_catalog

# Symbole ouvrant en tête de titre -> motif du symbole fermant à retirer avec lui.
# Pour les apostrophes, « (?!\w) » évite de couper un mot comme Salem's.
CLOSING_SYMBOLS = {
    '"': '"', "“": "”", "«": "»", "(": r"\)", "[": r"\]", "{": r"\}",
    "'": r"'(?!\w)", "‘": r"’(?!\w)",
}


def display_title(title):
    """Retire les symboles placés avant le premier mot : « [REC]² (2009) » devient « REC² (2009) »."""
    title = title.strip()
    while title and not title[0].isalnum():
        symbol, title = title[0], title[1:].lstrip()
        if symbol in CLOSING_SYMBOLS:
            title = re.sub(CLOSING_SYMBOLS[symbol], "", title, count=1)
    return title.strip()


class Catalog:
    """Prépare les données une seule fois, au démarrage du serveur."""

    def __init__(self):
        movies, self.summary, self.metadata = load_catalog()
        self.recommender = MovieKNN(movies, self.summary)

        # Catalogue trié par titre, sans tenir compte des majuscules.
        movies["display_title"] = movies["title"].map(display_title)
        movies["sort_key"] = movies["display_title"].str.casefold()
        self.movies = movies.sort_values(["sort_key", "movie_id"]).set_index("movie_id")

        # Choix d’affichage : les titres qui commencent par un chiffre sont masqués.
        starts_with_letter = self.movies["display_title"].str[0].str.isalpha()
        self.visible_movies = self.movies[starts_with_letter]
        self.visible_summary = self.summary[self.summary.index.isin(self.visible_movies.index)]

    def stats(self):
        """Chiffres clés, distribution des notes et films qui ont reçu le plus de votes."""
        keys = ("dataset", "movies", "ratings", "users", "distribution")
        return {key: self.metadata[key] for key in keys} | {
            "visible_movies": len(self.visible_movies),
            "most_rated": self.to_json(self.visible_summary.nlargest(10, "votes").index),
        }

    def search(self, text):
        """Identifiants des films dont le titre contient le texte cherché."""
        titles = self.visible_movies[["display_title", "title"]]
        found = titles.apply(lambda column: column.str.contains(text, case=False, regex=False))
        return titles.index[found.any(axis=1)]

    def popular(self, min_votes):
        """Top films (US4). Le résumé est déjà trié par note moyenne puis par nombre de votes."""
        return self.visible_summary.index[self.visible_summary["votes"] >= min_votes]

    def similar(self, movie_id):
        """Films proches selon le KNN (US7), du plus proche au plus éloigné."""
        ranked = self.recommender.rank(movie_id).index
        return ranked[ranked.isin(self.visible_movies.index)]

    def to_json(self, movie_ids):
        """Transforme des identifiants en films lisibles par l’interface."""
        rows = []
        for movie_id in movie_ids:
            movie = self.movies.loc[movie_id]
            rated = movie_id in self.summary.index
            rows.append({
                "id": int(movie_id),
                "title": movie["display_title"],
                "genres": movie["genres"].split(),
                "rating": round(float(self.summary.at[movie_id, "average"]), 2) if rated else None,
                "votes": int(self.summary.at[movie_id, "votes"]) if rated else 0,
            })
        return rows
