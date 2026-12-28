"""Nettoyage du catalogue et des notes MovieLens (US3)."""

GENRES = {
    "unknown", "Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Film_Noir", "Horror", "Musical", "Mystery",
    "Romance", "Sci_Fi", "Thriller", "War", "Western", "IMAX",
}
# Noms MovieLens remplacés pour obtenir un seul mot par genre.
RENAMED_GENRES = {"Children's": "Children", "Sci-Fi": "Sci_Fi", "Film-Noir": "Film_Noir",
                  "(no genres listed)": "unknown"}


def normalize_genres(value):
    """« Children's|Sci-Fi » devient « Children Sci_Fi »."""
    genres = [RENAMED_GENRES.get(genre, genre) for genre in value.split("|")]
    if not GENRES.issuperset(genres):
        raise ValueError(f"Genre MovieLens inconnu : {value}")
    return " ".join(genres)


def clean_movies(movies):
    """Retire les films sans titre et les doublons, puis normalise les genres."""
    movies = movies.dropna(subset=["movie_id", "title"]).copy()
    movies["title"] = movies["title"].str.strip()
    movies = movies[movies["title"] != ""].drop_duplicates("movie_id").copy()
    movies["genres"] = movies["genres"].fillna("(no genres listed)").map(normalize_genres)
    return movies[["movie_id", "title", "genres"]].sort_values("movie_id", ignore_index=True)


def clean_ratings(ratings, movies):
    """Garde les notes valides et le dernier vote de chaque utilisateur pour un film."""
    ratings = ratings.dropna()
    valid_rating = ratings["rating"].between(0.5, 5) & (ratings["rating"] * 2 % 1 == 0)
    known_movie = ratings["movie_id"].isin(movies["movie_id"])
    return (
        ratings[valid_rating & known_movie]
        .sort_values("timestamp", kind="stable")
        .drop_duplicates(["user_id", "movie_id"], keep="last")
        .reset_index(drop=True)
    )
