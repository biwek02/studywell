import unittest

from app.ai_engine.weak_topic_engine import (
    analyze_weak_topics
)


class TestWeakTopicEngine(unittest.TestCase):

    def test_weak_concept(self):

        records = [

            {
                "concept": "Taylor Series",
                "is_answered": True,
                "is_correct": False
            },

            {
                "concept": "Taylor Series",
                "is_answered": True,
                "is_correct": True
            }

        ]

        result = analyze_weak_topics(
            records
        )

        self.assertEqual(
            result["weak_concepts"], 1
        )

        self.assertEqual(
            result["weak_topics"][0]["accuracy"],
            50
        )

        self.assertEqual(
            result["recommended_revision_minutes"],
            30
        )


    def test_strong_concept(self):

        records = [

            {
                "concept": "Power Series",
                "is_answered": True,
                "is_correct": True
            },

            {
                "concept": "Power Series",
                "is_answered": True,
                "is_correct": True
            }

        ]

        result = analyze_weak_topics(
            records
        )

        self.assertEqual(
            result["strong_concepts"], 1
        )

        self.assertEqual(
            result["weak_concepts"], 0
        )


    def test_unanswered_questions(self):

        records = [

            {
                "concept": "Ratio Test",
                "is_answered": False,
                "is_correct": False
            }

        ]

        result = analyze_weak_topics(
            records
        )

        self.assertEqual(
            result["concepts"][0]["status"],
            "not_assessed"
        )

        self.assertIsNone(
            result["concepts"][0]["accuracy"]
        )


    def test_limited_evidence(self):

        records = [

            {
                "concept": "Maclaurin Series",
                "is_answered": True,
                "is_correct": False
            }

        ]

        result = analyze_weak_topics(
            records
        )

        self.assertEqual(
            result["concepts"][0]["status"],
            "limited_evidence"
        )

        self.assertEqual(
            result["weak_concepts"], 0
        )


    def test_empty_records(self):

        result = analyze_weak_topics([])

        self.assertEqual(
            result["total_concepts"], 0
        )

        self.assertEqual(
            result["weak_concepts"], 0
        )


    def test_revision_priority(self):

        records = [

            {
                "concept": "Power Series",
                "is_answered": True,
                "is_correct": False
            },

            {
                "concept": "Power Series",
                "is_answered": True,
                "is_correct": False
            },

            {
                "concept": "Taylor Series",
                "is_answered": True,
                "is_correct": True
            },

            {
                "concept": "Taylor Series",
                "is_answered": True,
                "is_correct": False
            }

        ]

        result = analyze_weak_topics(
            records
        )

        self.assertEqual(

            result["weak_topics"][0]["concept"],

            "Power Series"

        )


if __name__ == "__main__":

    unittest.main(verbosity=2)