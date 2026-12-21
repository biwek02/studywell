import unittest

from app.ai_engine.quiz_scoring import (
    evaluate_quiz,
    classify_performance
)


class TestQuizScoring(unittest.TestCase):

    def create_question(

        self,

        question_id,

        correct,

        student,

        points=1

    ):

        return {

            "id": question_id,

            "question_type": "fill_blank",

            "correct_answer": correct,

            "student_answer": student,

            "points": points

        }


    def test_perfect_score(self):

        questions = [

            self.create_question(1, "A", "A"),

            self.create_question(2, "B", "B")

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(result["score"], 100)

        self.assertTrue(result["passed"])

        self.assertEqual(
            result["correct_count"],
            2
        )


    def test_half_score(self):

        questions = [

            self.create_question(1, "A", "A"),

            self.create_question(2, "B", "C")

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(result["score"], 50)

        self.assertFalse(result["passed"])


    def test_weighted_points(self):

        questions = [

            self.create_question(1, "A", "A", 3),

            self.create_question(2, "B", "C", 1)

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(result["score"], 75)

        self.assertEqual(
            result["earned_points"],
            3
        )

        self.assertTrue(result["passed"])


    def test_unanswered_question(self):

        questions = [

            self.create_question(1, "A", "A"),

            self.create_question(2, "B", "")

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(
            result["unanswered_count"],
            1
        )

        self.assertEqual(
            result["incorrect_count"],
            0
        )

        self.assertEqual(
            result["completion_percentage"],
            50
        )

        self.assertEqual(result["score"], 50)


    def test_all_unanswered(self):

        questions = [

            self.create_question(1, "A", ""),

            self.create_question(2, "B", None)

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(result["score"], 0)

        self.assertEqual(
            result["unanswered_count"],
            2
        )

        self.assertFalse(result["passed"])


    def test_custom_passing_score(self):

        questions = [

            self.create_question(1, "A", "A", 3),

            self.create_question(2, "B", "C", 1)

        ]

        result = evaluate_quiz(

            questions,

            passing_score=80

        )

        self.assertEqual(result["score"], 75)

        self.assertFalse(result["passed"])


    def test_exact_passing_score(self):

        questions = [

            self.create_question(1, "A", "A", 7),

            self.create_question(2, "B", "C", 3)

        ]

        result = evaluate_quiz(questions)

        self.assertEqual(result["score"], 70)

        self.assertTrue(result["passed"])


    def test_empty_quiz(self):

        with self.assertRaises(ValueError):

            evaluate_quiz([])


    def test_invalid_passing_score(self):

        questions = [

            self.create_question(1, "A", "A")

        ]

        with self.assertRaises(ValueError):

            evaluate_quiz(

                questions,

                passing_score=110

            )


    def test_duplicate_question_ids(self):

        questions = [

            self.create_question(1, "A", "A"),

            self.create_question(1, "B", "B")

        ]

        with self.assertRaises(ValueError):

            evaluate_quiz(questions)


    def test_performance_classification(self):

        self.assertEqual(

            classify_performance(95),

            "excellent"

        )

        self.assertEqual(

            classify_performance(85),

            "very_good"

        )

        self.assertEqual(

            classify_performance(75),

            "good"

        )

        self.assertEqual(

            classify_performance(65),

            "needs_improvement"

        )

        self.assertEqual(

            classify_performance(40),

            "needs_revision"

        )


if __name__ == "__main__":

    unittest.main(verbosity=2)