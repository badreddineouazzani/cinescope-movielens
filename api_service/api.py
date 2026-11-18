"""CinéScope, plateforme FastAPI pour MovieLens 32M local."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api_service.recommendation_filters import RecommendationFilters
from data_science.knn import MovieKNN
from data_science.storage import ROOT, load_catalog

WEB = ROOT / "frontend" / "dist"


def display_title(title):
    title = title.strip()
    pairs = {"\"": "\"", "'": "'", "“": "”", "‘": "’", "«": "»", "(": ")", "[": "]", "{": "}"}
    while title and not title[0].isalnum():
        opening = title[0]
        title = title[1:].lstrip()
        closing = pairs.get(opening)
        if closing:
            end = title.find(closing)
            # L’apostrophe de Salem's reste dans le nom ; celle de 'Human' est un délimiteur.
            is_delimiter = end >= 0 and (closing not in ("'", "’")
                or end + 1 == len(title) or not title[end + 1].isalnum())
            if is_delimiter:
                title = title[:end] + title[end + 1:]
    return title.strip()


class Catalog:
    def __init__(self):
        movies, self.summary, self.metadata = load_catalog()
        self.movies = movies.assign(display_title=movies["title"].map(display_title)).sort_values(
            ["display_title", "movie_id"], kind="stable",
            key=lambda column: column.str.casefold() if column.name == "display_title" else column,
        ).set_index("movie_id")
        self.visible_movies = self.movies.loc[self.movies["display_title"].str[0].str.isalpha()]
        self.filters = RecommendationFilters(self.movies)
        self.recommender = MovieKNN(movies, self.summary)

    def records(self, ids):
        rows = []
        for movie_id in ids:
            movie = self.movies.loc[movie_id]
            stats = self.summary.loc[movie_id] if movie_id in self.summary.index else None
            row = {"id": int(movie_id), "title": movie.display_title,
                   "genres": movie.genres.split(),
                   "rating": round(float(stats.average), 2) if stats is not None else None,
                   "votes": int(stats.votes) if stats is not None else 0}
            rows.append(row)
        return rows


@asynccontextmanager
async def lifespan(app):
    app.state.catalog = Catalog()
    yield


app = FastAPI(title="CinéScope", description="Catalogue et recommandations MovieLens 32M local",
              version="2.0.0", lifespan=lifespan)
app.mount("/assets", StaticFiles(directory=WEB / "assets", check_dir=False), name="assets")


@app.get("/", include_in_schema=False)
def index():
    page = WEB / "index.html"
    if not page.is_file():
        raise HTTPException(503, "Compilez le frontend avec npm --prefix frontend run build.")
    return FileResponse(page)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/stats")
def stats(request: Request):
    catalog = request.app.state.catalog
    visible_summary = catalog.summary.loc[catalog.summary.index.isin(catalog.visible_movies.index)]
    return {key: catalog.metadata[key] for key in ("dataset", "movies", "ratings", "users", "distribution")} | {
            "visible_movies": len(catalog.visible_movies),
            "most_rated": catalog.records(visible_summary.nlargest(10, "votes").index)}


@app.get("/api/movies")
def movies(request: Request, q: str = Query("", max_length=120),
           limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    catalog = request.app.state.catalog
    query = q.strip()
    matches = catalog.visible_movies.loc[
        catalog.visible_movies["display_title"].str.contains(query, case=False, regex=False)
        | catalog.visible_movies["title"].str.contains(query, case=False, regex=False)
    ]
    return {"movies": catalog.records(matches.index[offset:offset + limit]),
            "total": len(matches), "offset": offset, "limit": limit}


@app.get("/api/popular")
def popular(request: Request, min_votes: int = Query(20, ge=1, le=1000),
            limit: int = Query(10, ge=1, le=50)):
    catalog = request.app.state.catalog
    top = catalog.summary.loc[(catalog.summary["votes"] >= min_votes)
                              & catalog.summary.index.isin(catalog.visible_movies.index)].head(limit)
    return catalog.records(top.index)


@app.get("/api/recommendation-filters")
def recommendation_filters(request: Request):
    catalog = request.app.state.catalog
    return catalog.filters.options()


@app.get("/api/recommendations")
def recommend(request: Request, movie_id: int = Query(ge=1),
              limit: int = Query(10, ge=1, le=50),
              genre: str | None = Query(None, max_length=32),
              decade: int | None = Query(None, ge=1800, le=2100, multiple_of=10)):
    catalog = request.app.state.catalog
    if movie_id not in catalog.movies.index:
        raise HTTPException(404, "Film introuvable.")
    if genre is not None and genre not in catalog.filters.genres:
        raise HTTPException(422, "Genre inconnu.")
    ranked_ids = catalog.recommender.rank(movie_id).index
    matches = catalog.filters.apply(ranked_ids, genre, decade)
    matches = matches[matches.isin(catalog.visible_movies.index)]
    return {"movies": catalog.records(matches[:limit])}
