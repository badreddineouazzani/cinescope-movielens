import { formatGenres, formatNumber } from "../format";

// Liste numérotée de films. Avec votesOnly, le nombre de votes remplace la note.
export default function FilmList({ films, empty = "Aucun film pour cette sélection.", votesOnly = false }) {
  if (!films.length) return <p className="empty">{empty}</p>;

  return <ol className="ranking">
    {films.map((film, index) => {
      const votes = formatNumber(film.votes);
      const rating = film.rating === null ? "—" : `${formatNumber(film.rating)} / 5`;
      return <li key={film.id}>
        <span className="rank">{String(index + 1).padStart(2, "0")}</span>
        <div>
          <div className="film-title">{film.title}</div>
          <div className="genres">{formatGenres(film.genres)}</div>
        </div>
        <div className="score">
          <strong>{votesOnly ? votes : rating}</strong>
          <small>{votesOnly ? "votes" : `${votes} votes`}</small>
        </div>
      </li>;
    })}
  </ol>;
}
