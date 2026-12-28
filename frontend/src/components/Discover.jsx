import { useState } from "react";
import { useApi } from "../api";
import { formatNumber } from "../format";
import FilmList from "./FilmList";

const FIGURES = { visible_movies: "Films", ratings: "Notes", users: "Utilisateurs" };
const VOTE_THRESHOLDS = [10, 20, 50, 100, 200];

// Page d'accueil : chiffres du catalogue et Top 10 avec un seuil de votes réglable.
export default function Discover({ stats, error }) {
  const [minVotes, setMinVotes] = useState(20);
  const top = useApi("popular", { min_votes: minVotes });

  return <section>
    <div className="hero">
      <div className="hero-content">
        <span className="dataset-tag">MovieLens 32M</span>
        <h1>Quel film regarder<br /><em>ce soir&nbsp;?</em></h1>
        <p>Explorez les films les mieux notés ou trouvez des titres proches de vos favoris.</p>
        <a className="primary" href="#recommandations">Trouver un film <span aria-hidden="true">→</span></a>
      </div>
      <div className="hero-photo" role="img" aria-label="Salle de cinéma aux fauteuils rouges" />
    </div>

    <dl className="stats" aria-label="Chiffres du catalogue">
      {Object.entries(FIGURES).map(([key, label]) =>
        <div key={key}><dt>{label}</dt><dd>{stats ? formatNumber(stats[key]) : "—"}</dd></div>)}
    </dl>
    {error && <p className="error" role="status">{error}</p>}

    <section className="section">
      <div className="section-head">
        <h2>Les mieux notés</h2>
        <label className="threshold">Votes minimum
          <select value={minVotes} onChange={event => setMinVotes(event.target.value)}>
            {VOTE_THRESHOLDS.map(value => <option key={value}>{value}</option>)}
          </select>
        </label>
      </div>
      <div aria-live="polite">
        {top.error && <p className="error">{top.error}</p>}
        {top.data && <FilmList films={top.data} />}
        {!top.data && !top.error && <p className="empty">Chargement…</p>}
      </div>
    </section>
  </section>;
}
