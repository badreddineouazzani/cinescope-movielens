import { useEffect, useState } from "react";

// Appelle l'API et renvoie le JSON, ou lève une erreur lisible par l'utilisateur.
export async function fetchApi(path, params = {}, signal) {
  const response = await fetch(`/api/${path}?${new URLSearchParams(params)}`, { signal });
  if (response.ok) return response.json();
  const body = await response.json().catch(() => ({}));
  throw new Error(typeof body.detail === "string" ? body.detail : "Impossible de charger ces données.");
}

// Charge une route de l'API dans un composant. Avec path = null, aucune requête n'est envoyée.
// Si les paramètres ou trigger changent, la requête précédente est annulée et une nouvelle part.
export function useApi(path, params = {}, trigger = null) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const query = new URLSearchParams(params).toString();

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    const update = next => { if (!controller.signal.aborted) setState(next); };
    setState(previous => ({ ...previous, error: null, loading: true }));
    fetchApi(path, new URLSearchParams(query), controller.signal)
      .then(data => update({ data, error: null, loading: false }))
      .catch(error => update({ data: null, error: error.message, loading: false }));
    return () => controller.abort();
  }, [path, query, trigger]);

  return state;
}
