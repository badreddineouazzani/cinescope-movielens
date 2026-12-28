// Affichage en français : nombres (32 000 204) et noms des genres MovieLens.
const formatter = new Intl.NumberFormat("fr-FR");

export const formatNumber = value => formatter.format(value);

const GENRES = {
  Adventure: "Aventure", Children: "Jeunesse", Comedy: "Comédie", Crime: "Policier",
  Documentary: "Documentaire", Drama: "Drame", Fantasy: "Fantastique", Film_Noir: "Film noir",
  Horror: "Horreur", Musical: "Comédie musicale", Mystery: "Mystère", Sci_Fi: "Science-fiction",
  War: "Guerre", unknown: "Genre inconnu"
};

// Les genres identiques en français (Action, Animation, Romance…) restent tels quels.
export const formatGenres = genres => genres.map(genre => GENRES[genre] ?? genre).join(" · ");
