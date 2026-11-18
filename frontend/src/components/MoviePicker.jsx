import { useEffect, useRef, useState } from "react";
import { fetchApi } from "../api";

const pageSize = 100;
const rowHeight = 44;
const listHeight = 264;
const overscan = 3;

export default function MoviePicker({ value, onChange }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [retry, setRetry] = useState(0);
  const [search, setSearch] = useState({ query: null, films: [], total: 0, loading: true, error: null });
  const [activeIndex, setActiveIndex] = useState(0);
  const [scrollTop, setScrollTop] = useState(0);
  const root = useRef(null);
  const list = useRef(null);
  const trigger = useRef(null);
  const nextRequest = useRef(null);
  const ready = search.query === query;
  const films = ready ? search.films : [];
  const hasMore = ready && films.length < search.total;
  const start = Math.max(0, Math.floor(scrollTop / rowHeight) - overscan);
  const end = Math.min(films.length, start + Math.ceil(listHeight / rowHeight) + overscan * 2);

  useEffect(() => {
    const controller = new AbortController();
    nextRequest.current?.abort();
    nextRequest.current = null;
    const timer = setTimeout(() => {
      setSearch({ query, films: [], total: 0, loading: true, error: null });
      fetchApi("movies", { q: query, limit: pageSize, offset: 0 }, controller.signal).then(result => {
        if (!controller.signal.aborted) {
          setSearch({ query, films: result.movies, total: result.total, loading: false, error: null });
        }
      }).catch(error => {
        if (!controller.signal.aborted) {
          setSearch({ query, films: [], total: 0, loading: false, error: error.message });
        }
      });
    }, 150);
    return () => {
      clearTimeout(timer);
      controller.abort();
      nextRequest.current?.abort();
    };
  }, [query, retry]);

  useEffect(() => {
    if (!open) return;
    function dismiss(event) {
      if (!root.current?.contains(event.target)) setOpen(false);
    }
    document.addEventListener("pointerdown", dismiss);
    return () => document.removeEventListener("pointerdown", dismiss);
  }, [open]);

  useEffect(() => {
    if (!open || !list.current) return;
    const top = activeIndex * rowHeight;
    if (top < list.current.scrollTop) list.current.scrollTop = top;
    else if (top + rowHeight > list.current.scrollTop + listHeight) {
      list.current.scrollTop = top + rowHeight - listHeight;
    }
  }, [activeIndex, open]);

  async function loadMore(retrying = false) {
    if (!hasMore || search.loading || nextRequest.current || (search.error && !retrying)) return false;
    const controller = new AbortController();
    nextRequest.current = controller;
    const requestedQuery = query;
    setSearch(previous => ({ ...previous, loading: true, error: null }));
    try {
      const result = await fetchApi("movies", {
        q: requestedQuery, limit: pageSize, offset: films.length,
      }, controller.signal);
      if (controller.signal.aborted) return false;
      setSearch(previous => previous.query === requestedQuery ? {
        ...previous, films: [...previous.films, ...result.movies],
        total: result.total, loading: false, error: null,
      } : previous);
      return true;
    } catch (error) {
      if (!controller.signal.aborted) {
        setSearch(previous => previous.query === requestedQuery
          ? { ...previous, loading: false, error: error.message } : previous);
      }
      return false;
    } finally {
      if (nextRequest.current === controller) nextRequest.current = null;
    }
  }

  function choose(film) {
    onChange(film);
    setOpen(false);
    trigger.current?.focus();
  }

  function toggle() {
    if (!open) setActiveIndex(Math.max(0, films.findIndex(film => film.id === value?.id)));
    setOpen(!open);
  }

  function keyDown(event) {
    if (["ArrowDown", "ArrowUp", "Home", "End", "Enter", " ", "Escape"].includes(event.key)) {
      event.preventDefault();
    }
    if (event.key === "Escape" || event.key === "Tab") {
      setOpen(false);
      return;
    }
    if (!open && ["ArrowDown", "ArrowUp", "Enter", " ", "Home", "End"].includes(event.key)) {
      setActiveIndex(event.key === "End" ? Math.max(0, films.length - 1)
        : Math.max(0, films.findIndex(film => film.id === value?.id)));
      setOpen(true);
      return;
    }
    if (!open) return;
    if (event.key === "ArrowDown") {
      if (activeIndex < films.length - 1) setActiveIndex(activeIndex + 1);
      else if (hasMore) loadMore().then(loaded => { if (loaded) setActiveIndex(activeIndex + 1); });
    } else if (event.key === "ArrowUp") setActiveIndex(Math.max(0, activeIndex - 1));
    else if (event.key === "Home") setActiveIndex(0);
    else if (event.key === "End") setActiveIndex(Math.max(0, films.length - 1));
    else if (["Enter", " "].includes(event.key) && films[activeIndex]) choose(films[activeIndex]);
  }

  function scroll(event) {
    const element = event.currentTarget;
    setScrollTop(element.scrollTop);
    if (element.scrollHeight - element.scrollTop - element.clientHeight < rowHeight * 3) loadMore();
  }

  return <div className="movie-picker" ref={root} onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
  }}>
    <label htmlFor="query">Rechercher par titre</label>
    <input id="query" type="search" placeholder="Rechercher un film…" autoComplete="off"
      maxLength={120} value={query} onKeyDown={event => {
        if (event.key === "ArrowDown") {
          event.preventDefault();
          setActiveIndex(0);
          setOpen(true);
          trigger.current?.focus();
        } else if (event.key === "Escape") setOpen(false);
      }} onChange={event => {
        setQuery(event.target.value);
        onChange(null);
        setActiveIndex(0);
        setScrollTop(0);
        if (list.current) list.current.scrollTop = 0;
        setOpen(true);
      }} />
    <label id="film-label" htmlFor="film">Film</label>
    <div className="movie-select">
      <button id="film" ref={trigger} type="button" className="movie-trigger" role="combobox"
        aria-labelledby="film-label film-value" aria-expanded={open} aria-controls="film-listbox"
        aria-haspopup="listbox" aria-required="true"
        aria-activedescendant={open && films[activeIndex] && activeIndex >= start && activeIndex < end
          ? `film-option-${films[activeIndex].id}` : undefined}
        onClick={toggle} onKeyDown={keyDown}>
        <span id="film-value">{value?.title ?? "Choisissez un film"}</span>
        <span aria-hidden="true">⌄</span>
      </button>
      {open && <div className="movie-popup">
        <div id="film-listbox" role="listbox" aria-labelledby="film-label" ref={list}
          className="movie-options" aria-busy={!ready || search.loading} onScroll={scroll}>
          <div style={{ height: films.length * rowHeight, position: "relative" }}>
            {films.slice(start, end).map((film, index) => <div key={film.id}
              id={`film-option-${film.id}`} role="option" aria-selected={value?.id === film.id}
              aria-posinset={start + index + 1} aria-setsize={search.total} title={film.title}
              className={`movie-option${activeIndex === start + index ? " active" : ""}`}
              style={{ position: "absolute", top: (start + index) * rowHeight, height: rowHeight }}
              onMouseDown={event => event.preventDefault()}
              onClick={() => choose(film)} onMouseMove={() => setActiveIndex(start + index)}>
              {film.title}
            </div>)}
          </div>
          {(!ready || search.loading) && <p className="movie-message" role="status">Chargement…</p>}
          {ready && !search.loading && !films.length && !search.error
            && <p className="movie-message" role="status">Aucun film trouvé</p>}
        </div>
        {ready && search.error && <div className="movie-message error" role="alert">
          <p>{search.error}</p>
          <button type="button" onClick={() => films.length ? loadMore(true) : setRetry(retry + 1)}>
            Réessayer
          </button>
        </div>}
      </div>}
    </div>
    <p className="movie-count" role="status">{!ready || (search.loading && !films.length)
      ? "Recherche…" : search.error && !films.length ? "Catalogue indisponible"
        : `${search.total.toLocaleString("fr-FR")} film${search.total === 1 ? "" : "s"}`}</p>
  </div>;
}
