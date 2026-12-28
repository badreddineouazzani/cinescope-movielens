import { useEffect, useState } from "react";
import { fetchApi } from "../api";
import { formatNumber } from "../format";

const PAGE_SIZE = 100;    // titres chargés à la fois
const TYPING_DELAY = 150; // attente (ms) après une frappe avant d'interroger l'API

// Recherche un film par titre. Le catalogue est trop grand pour être chargé d'un coup :
// l'API renvoie 100 titres, et « Afficher plus » demande les 100 suivants.
export default function MoviePicker({ value, onChange }) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const [attempt, setAttempt] = useState(0); // augmente quand on clique sur « Réessayer »
  const [films, setFilms] = useState([]);
  const [total, setTotal] = useState(null);  // null tant que la recherche n'a pas répondu
  const [error, setError] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const params = { q: query, limit: PAGE_SIZE, offset: page * PAGE_SIZE };
        const result = await fetchApi("movies", params, controller.signal);
        // La première page remplace la liste, les suivantes s'ajoutent à la fin.
        setFilms(previous => page === 0 ? result.movies : [...previous, ...result.movies]);
        setTotal(result.total);
      } catch (problem) {
        if (!controller.signal.aborted) setError(problem.message);
      }
    }, TYPING_DELAY);
    // Une nouvelle recherche annule la précédente, pour ne pas mélanger les résultats.
    return () => { clearTimeout(timer); controller.abort(); };
  }, [query, page, attempt]);

  function search(text) {
    setQuery(text);
    setPage(0);
    setFilms([]);
    setTotal(null);
    setError(null);
    onChange(null);
  }

  function retry() {
    setError(null);
    setAttempt(attempt + 1);
  }

  let status = "Recherche…";
  if (total !== null) status = `${formatNumber(total)} film${total > 1 ? "s" : ""}`;
  else if (error) status = "Catalogue indisponible";

  return <div className="movie-picker">
    <label htmlFor="query">Rechercher par titre</label>
    <input id="query" type="search" placeholder="Rechercher un film…" autoComplete="off"
      maxLength={120} value={query} onChange={event => search(event.target.value)} />

    <ul className="movie-options" aria-label="Films trouvés">
      {films.map(film => <li key={film.id}>
        <button type="button" className="movie-option" title={film.title}
          aria-pressed={film.id === value?.id} onClick={() => onChange(film)}>{film.title}</button>
      </li>)}
      {!error && films.length < total && <li>
        <button type="button" className="movie-more"
          onClick={() => setPage(Math.floor(films.length / PAGE_SIZE))}>Afficher plus</button>
      </li>}
    </ul>
    {error && <p className="error" role="alert">
      {error} <button type="button" className="movie-more" onClick={retry}>Réessayer</button>
    </p>}
    <p className="movie-count" role="status">{status}</p>
  </div>;
}
