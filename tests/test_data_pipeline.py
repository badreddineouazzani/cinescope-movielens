"""Tests de la préparation, du KNN et des titres affichés, sur de petits exemples."""
from io import StringIO
import unittest

import pandas as pd

from api_service.catalog import display_title
from data_science.cleaning import clean_movies, clean_ratings
from data_science.knn import MovieKNN
from data_science.prepare import chronological_split, user_batches


class PipelineTests(unittest.TestCase):
    def test_user_crossing_chunk_boundary_keeps_latest_vote_and_half_star(self):
        source = StringIO("userId,movieId,rating,timestamp\n"
                          "1,1,1.0,10\n1,2,0.5,20\n1,1,4.5,30\n"
                          "2,1,3.0,40\n2,2,5.0,50\n")
        batches = list(user_batches(source, 2))
        self.assertEqual([set(batch.user_id) for batch in batches], [{1}, {2}])
        movies = pd.DataFrame({"movie_id": [1, 2]})
        cleaned = clean_ratings(batches[0], movies)
        self.assertEqual(dict(zip(cleaned.movie_id, cleaned.rating)), {2: 0.5, 1: 4.5})

    def test_split_uses_each_users_latest_ratings_for_test(self):
        ratings = pd.DataFrame({"user_id": [1] * 5 + [2] * 5,
                                "movie_id": list(range(1, 11)),
                                "rating": [4.5] * 10,
                                "timestamp": [5, 1, 4, 3, 2, 9, 7, 8, 10, 6]})
        train, test = chronological_split(ratings)
        self.assertEqual(len(train), 8)
        self.assertEqual(len(test), 2)
        self.assertTrue((train.groupby("user_id").timestamp.max()
                         <= test.groupby("user_id").timestamp.min()).all())
        self.assertFalse(set(zip(train.user_id, train.movie_id)) & set(zip(test.user_id, test.movie_id)))

    def test_genres_become_single_words(self):
        movies = clean_movies(pd.DataFrame({"movie_id": [1, 2], "title": ["Example (2023)", "Unknown"],
                                           "genres": ["Children|Sci-Fi|Film-Noir|IMAX", "(no genres listed)"]}))
        self.assertEqual(movies.genres.tolist(), ["Children Sci_Fi Film_Noir IMAX", "unknown"])

    def test_knn_ranks_closest_film_first_and_ignores_films_without_common_genre(self):
        movies = pd.DataFrame({
            "movie_id": [1, 2, 3, 4, 5],
            "title": ["A (2000)", "B (2001)", "C (1950)", "D (2000)", "E (2000)"],
            "genres": ["Comedy Drama", "Comedy Drama", "Comedy", "Horror", "unknown"]})
        summary = pd.DataFrame({"average": [4.0] * 5, "votes": [100] * 5},
                               index=movies["movie_id"])
        knn = MovieKNN(movies, summary)
        self.assertEqual(knn.rank(1).index.tolist(), [2, 3])
        self.assertEqual(knn.rank(1, excluded={2}).index.tolist(), [3])
        self.assertTrue(knn.rank(5).empty)

    def test_display_title_removes_leading_symbols(self):
        for title, expected in {"[REC]² (2009)": "REC² (2009)", "#Xmas (2022)": "Xmas (2022)",
                                "'Salem's Lot": "Salem's Lot", "Toy Story (1995)": "Toy Story (1995)"}.items():
            self.assertEqual(display_title(title), expected)


if __name__ == "__main__":
    unittest.main()
