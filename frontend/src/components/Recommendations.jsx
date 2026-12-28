import { useState } from "react";
import { useApi } from "../api";
import FilmList from "./FilmList";
import MoviePicker from "./MoviePicker";

// Page Recommandations : on choisit un film, puis l'API renvoie les 10 plus proches (KNN).
export default function Recommendations() {
  const [movie, setMovie] = useState(null);         // film choisi dans la liste
  const [submitted, setSubmitted] = useState(null); // film envoyé avec le bouton
  const { data, error, loading } = useApi(
    submitted && "recommendations", submitted ? { movie_id: submitted.id } : {}, submitted);

  function submit(event) {
    event.preventDefault();
    setSubmitted({ ...movie }); // nouvel objet : un second clic relance la recherche
  }

  let results;
  if (!submitted) results = <p className="empty">Choisissez un film pour lancer la recherche.</p>;
  else if (loading) results = <p className="empty">Recherche en cours…</p>;
  else if (error) results = <p className="error">{error}</p>;
  else results = <FilmList films={data.movies} empty="Aucun film similaire pour ce titre." />;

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
        <div aria-live="polite" aria-busy={Boolean(submitted) && loading}>{results}</div>
      </section>
    </div>
  </section>;
}
