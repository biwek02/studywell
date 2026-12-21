import unittest

from app.ai_engine.quiz_evaluator import (
    evaluate_answer
)


class TestQuizEvaluator(unittest.TestCase):

    def test_multiple_choice_correct(self):

        result = evaluate_answer(

            question_type="multiple_choice",

            correct_answer="Geometric Series",

            student_answer="Geometric Series",

            points=2

        )

        self.assertTrue(result["is_correct"])

        self.assertEqual(
            result["earned_points"],
            2
        )


    def test_multiple_choice_incorrect(self):

        result = evaluate_answer(

            question_type="multiple_choice",

            correct_answer="Geometric Series",

            student_answer="Taylor Series"

        )

        self.assertFalse(result["is_correct"])

        self.assertEqual(
            result["earned_points"],
            0
        )


    def test_true_false_correct(self):

        result = evaluate_answer(

            question_type="true_false",

            correct_answer="True",

            student_answer="true"

        )

        self.assertTrue(result["is_correct"])


    def test_true_false_incorrect(self):

        result = evaluate_answer(

            question_type="true_false",

            correct_answer="False",

            student_answer="True"

        )

        self.assertFalse(result["is_correct"])


    def test_fill_blank_correct(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="Maclaurin Series",

            student_answer="Maclaurin Series"

        )

        self.assertTrue(result["is_correct"])


    def test_case_insensitive_text(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="Maclaurin Series",

            student_answer="maclaurin series",

            case_sensitive=False

        )

        self.assertTrue(result["is_correct"])


    def test_mathematical_case_sensitivity(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="x",

            student_answer="X"

        )

        self.assertFalse(result["is_correct"])


    def test_mathematical_incorrect_answer(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="x²",

            student_answer="x³"

        )

        self.assertFalse(result["is_correct"])


    def test_alternative_answer(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="Artificial Intelligence",

            student_answer="AI",

            accepted_answers=[

                "AI"

            ]

        )

        self.assertTrue(result["is_correct"])


    def test_whitespace_normalization(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="Power Series",

            student_answer="  Power   Series  "

        )

        self.assertTrue(result["is_correct"])


    def test_unanswered_question(self):

        result = evaluate_answer(

            question_type="fill_blank",

            correct_answer="Power Series",

            student_answer=""

        )

        self.assertFalse(result["is_answered"])

        self.assertFalse(result["is_correct"])

        self.assertEqual(
            result["earned_points"],
            0
        )


    def test_none_answer(self):

        result = evaluate_answer(

            question_type="true_false",

            correct_answer="True",

            student_answer=None

        )

        self.assertFalse(result["is_answered"])


    def test_explanation(self):

        result = evaluate_answer(

            question_type="true_false",

            correct_answer="True",

            student_answer="False",

            explanation=(
                "A Maclaurin series is a Taylor "
                "series centered at zero."
            )

        )

        self.assertIsNotNone(
            result["explanation"]
        )


    def test_invalid_question_type(self):

        with self.assertRaises(ValueError):

            evaluate_answer(

                question_type="unknown",

                correct_answer="A",

                student_answer="A"

            )


    def test_invalid_points(self):

        with self.assertRaises(ValueError):

            evaluate_answer(

                question_type="multiple_choice",

                correct_answer="A",

                student_answer="A",

                points=-1

            )


    def test_invalid_true_false_key(self):

        with self.assertRaises(ValueError):

            evaluate_answer(

                question_type="true_false",

                correct_answer="Maybe",

                student_answer="True"

            )


if __name__ == "__main__":

    unittest.main(verbosity=2)