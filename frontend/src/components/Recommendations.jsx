import { useEffect, useState } from "react";
import { fetchApi } from "../api";
import FilmList from "./FilmList";
import MoviePicker from "./MoviePicker";

export default function Recommendations() {
  const [movie, setMovie] = useState(null);
  const [selection, setSelection] = useState(null);
  const [response, setResponse] = useState({ selection: null, films: null, error: null });

  useEffect(() => {
    if (!selection) return;
    const controller = new AbortController();
    fetchApi("recommendations", { movie_id: selection.movie }, controller.signal).then(({ movies }) => {
      if (!controller.signal.aborted) setResponse({ selection, films: movies, error: null });
    }).catch(error => {
      if (!controller.signal.aborted) setResponse({ selection, films: null, error: error.message });
    });
    return () => controller.abort();
  }, [selection]);

  const loading = selection !== response.selection;

  function submit(event) {
    event.preventDefault();
    if (movie) {
      setSelection({ movie: movie.id });
    }
  }

  return <section>
    <div className="page-head">
      <h1>Films similaires</h1>
      <p>Choisissez un film que vous aimez pour découvrir des titres du même genre.</p>
    </div>
    <div className="recommend-grid">
      <form className="controls" onSubmit={submit}>
        <MoviePicker value={movie} onChange={setMovie} />
        <button className="primary" type="submit" disabled={!movie}>
          Afficher les films <span aria-hidden="true">→</span>
        </button>
      </form>
      <section className="reco-results">
        <h2>Films suggérés</h2>
        <div id="recommendations" aria-live="polite" aria-busy={loading}>
          {!selection && <p className="empty">Choisissez un film pour lancer la recherche.</p>}
          {loading && <p className="empty">Recherche en cours…</p>}
          {selection && !loading && response.error && <p className="error">{response.error}</p>}
          {selection && !loading && response.films && <FilmList films={response.films}
            empty="Aucun film similaire pour ce titre." />}
        </div>
      </section>
    </div>
  </section>;
}
