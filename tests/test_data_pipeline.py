"""Régressions : frontières de blocs, demi-étoiles et découpage temporel."""
from io import StringIO
import unittest

import pandas as pd

from data_science.cleaning import clean_movies, clean_ratings
from data_science.prepare import chronological_split, user_batches


class PipelineTests(unittest.TestCase):
    def test_user_crossing_chunk_boundary_keeps_latest_vote_and_half_star(self):
        source = StringIO("userId,movieId,rating,timestamp\n"
                          "1,1,1.0,10\n1,2,0.5,20\n1,1,4.5,30\n"
                          "2,1,3.0,40\n2,2,5.0,50\n")
        batches = list(user_batches(source, 2))
        self.assertEqual([set(batch.user_id) for batch in batches], [{1}, {2}])
        movies = pd.DataFrame({"movie_id": [1, 2]})
        cleaned = clean_ratings(batches[0], [1], movies)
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

    def test_genres_match_existing_recommendation_filters(self):
        movies = clean_movies(pd.DataFrame({"movie_id": [1, 2], "title": ["Example (2023)", "Unknown"],
                                           "genres": ["Children|Sci-Fi|Film-Noir|IMAX", "(no genres listed)"]}))
        self.assertEqual(movies.genres.tolist(), ["Children Sci_Fi Film_Noir IMAX", "unknown"])


if __name__ == "__main__":
    unittest.main()
