import unittest
from unittest.mock import patch

from app.ai.tools.search_portfolio import MAX_COSINE_DISTANCE, _search


class CollectionStub:
    def __init__(self, distances):
        self.distances = distances

    def count(self):
        return len(self.distances)

    def query(self, **kwargs):
        self.query_kwargs = kwargs
        return {
            "documents": [["relevant content"] * len(self.distances)],
            "metadatas": [[{
                "source": "stories/example.md",
                "type": "story",
                "title": "Example",
            } for _ in self.distances]],
            "distances": [self.distances],
        }


class SearchPortfolioTests(unittest.TestCase):
    def test_includes_distance_for_results_under_threshold(self):
        collection = CollectionStub([MAX_COSINE_DISTANCE - 0.01])
        with patch("app.ai.tools.search_portfolio._get_collection", return_value=collection):
            result = _search("example question")

        self.assertFalse(result["no_relevant_results"])
        self.assertEqual(result["results"][0]["distance"], MAX_COSINE_DISTANCE - 0.01)
        self.assertEqual(collection.query_kwargs["include"], ["documents", "metadatas", "distances"])

    def test_returns_no_relevant_results_above_threshold(self):
        collection = CollectionStub([MAX_COSINE_DISTANCE + 0.01])
        with patch("app.ai.tools.search_portfolio._get_collection", return_value=collection):
            result = _search("unsupported question")

        self.assertTrue(result["no_relevant_results"])
        self.assertEqual(result["results"], [])
        self.assertEqual(result["message"], "No relevant results found.")

    def test_empty_collection_returns_no_relevant_results(self):
        collection = CollectionStub([])
        with patch("app.ai.tools.search_portfolio._get_collection", return_value=collection):
            result = _search("question")

        self.assertTrue(result["no_relevant_results"])
        self.assertIsNone(result["top_distance"])


if __name__ == "__main__":
    unittest.main()
