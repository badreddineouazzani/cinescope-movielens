"""Routes HTTP de CinéScope. Les calculs sont dans catalog.py et data_science/."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api_service.catalog import Catalog
from data_science.storage import ROOT

WEB = ROOT / "frontend" / "dist"  # interface React compilée


@asynccontextmanager
async def lifespan(app):
    """Charge le catalogue avant la première requête."""
    app.state.catalog = Catalog()
    yield


app = FastAPI(title="CinéScope", description="Catalogue et recommandations MovieLens 32M local",
              version="2.1.0", lifespan=lifespan)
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
    """Chiffres des pages Découvrir et Analyse."""
    return request.app.state.catalog.stats()


@app.get("/api/movies")
def movies(request: Request, q: str = Query("", max_length=120),
           limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    """Recherche par titre, page par page."""
    catalog = request.app.state.catalog
    found = catalog.search(q.strip())
    return {"movies": catalog.to_json(found[offset:offset + limit]),
            "total": len(found), "offset": offset, "limit": limit}


@app.get("/api/popular")
def popular(request: Request, min_votes: int = Query(20, ge=1, le=1000),
            limit: int = Query(10, ge=1, le=50)):
    """Films les mieux notés parmi ceux qui atteignent le seuil de votes."""
    catalog = request.app.state.catalog
    return catalog.to_json(catalog.popular(min_votes)[:limit])


@app.get("/api/recommendations")
def recommendations(request: Request, movie_id: int = Query(ge=1),
                    limit: int = Query(10, ge=1, le=50)):
    """Films similaires au film choisi."""
    catalog = request.app.state.catalog
    if movie_id not in catalog.movies.index:
        raise HTTPException(404, "Film introuvable.")
    return {"movies": catalog.to_json(catalog.similar(movie_id)[:limit])}
