import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { useApi } from "./api";
import Analysis from "./components/Analysis";
import Discover from "./components/Discover";
import Recommendations from "./components/Recommendations";
import "./style.css";

// Les trois pages : identifiant dans l'adresse (#accueil) et nom dans le menu.
const PAGES = { accueil: "Découvrir", recommandations: "Recommandations", analyse: "Analyse" };

function currentPage() {
  const id = window.location.hash.slice(1);
  return id in PAGES ? id : "accueil";
}

function App() {
  const [page, setPage] = useState(currentPage);
  const { data: stats, error } = useApi("stats");

  // Change de page quand l'adresse change (menu ou bouton retour du navigateur).
  useEffect(() => {
    function changePage() {
      setPage(currentPage());
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", changePage);
    return () => window.removeEventListener("hashchange", changePage);
  }, []);

  return <>
    <header className="top">
      <div className="top-inner">
        <a className="brand" href="#accueil">
          <span className="brand-mark" aria-hidden="true">▶</span>CinéScope
        </a>
        <nav aria-label="Navigation principale">
          {Object.entries(PAGES).map(([id, label]) =>
            <a key={id} href={`#${id}`} aria-current={page === id ? "page" : undefined}>{label}</a>)}
        </nav>
      </div>
    </header>
    {/* Les pages restent chargées mais cachées : on garde ainsi le film choisi en changeant de page. */}
    <main>
      <div hidden={page !== "accueil"}><Discover stats={stats} error={error} /></div>
      <div hidden={page !== "recommandations"}><Recommendations /></div>
      <div hidden={page !== "analyse"}><Analysis stats={stats} error={error} /></div>
    </main>
    <footer>
      <span>CinéScope</span>
      <a href="https://grouplens.org/datasets/movielens/32m/">Données GroupLens <span aria-hidden="true">↗</span></a>
    </footer>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
