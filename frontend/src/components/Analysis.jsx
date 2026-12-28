import { formatNumber } from "../format";
import FilmList from "./FilmList";

// Page Analyse : répartition des notes et films qui ont reçu le plus de votes.
export default function Analysis({ stats, error }) {
  // La barre la plus longue correspond à la note la plus fréquente.
  const highest = stats && Math.max(...stats.distribution.map(row => row.count));

  return <section>
    <div className="page-head">
      <h1>Analyse du catalogue</h1>
      <p>Distribution des notes et films les plus souvent évalués.</p>
    </div>
    {error && <p className="error" role="status">{error}</p>}
    {!stats && !error && <p className="empty">Chargement…</p>}
    {stats && <>
      <section className="section">
        <h2>Distribution des notes</h2>
        <div className="chart">
          {stats.distribution.map(({ rating, count }) => <div className="bar-row" key={rating}>
            <span>{rating}/5</span>
            <div className="bar-track"><div className="bar" style={{ width: `${count / highest * 100}%` }} /></div>
            <strong>{formatNumber(count)}</strong>
          </div>)}
        </div>
      </section>
      <section className="section">
        <h2>Les plus notés</h2>
        <FilmList films={stats.most_rated} votesOnly />
      </section>
    </>}
  </section>;
}
