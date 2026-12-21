import unittest

from datetime import date

from app.ai_engine.revision_engine import (

    generate_revision_plan

)


class TestRevisionEngine(unittest.TestCase):

    def setUp(self):

        self.analysis = {

            "topic_id": 1,

            "weak_topics": [

                {

                    "concept": "Power Series",

                    "accuracy": 20,

                    "revision_priority": 95,

                    "recommended_minutes": 45

                },

                {

                    "concept": "Taylor Series",

                    "accuracy": 50,

                    "revision_priority": 65,

                    "recommended_minutes": 30

                },

                {

                    "concept": "Ratio Test",

                    "accuracy": 65,

                    "revision_priority": 40,

                    "recommended_minutes": 20

                }

            ]

        }


    def test_revision_generation(self):

        result = generate_revision_plan(

            self.analysis

        )

        self.assertEqual(

            result["total_recommendations"],

            3

        )

        self.assertEqual(

            result["total_revision_minutes"],

            95

        )


    def test_revision_priority(self):

        result = generate_revision_plan(

            self.analysis

        )

        self.assertEqual(

            result["recommendations"][0]["concept"],

            "Power Series"

        )


    def test_capacity_limit(self):

        result = generate_revision_plan(

            self.analysis,

            max_daily_minutes=60,

            planning_days=1

        )

        self.assertLessEqual(

            result["total_revision_minutes"],

            60

        )

        self.assertEqual(

            result["unscheduled_minutes"],

            50

        )


    def test_empty_analysis(self):

        result = generate_revision_plan({

            "weak_topics": []

        })

        self.assertEqual(

            result["total_recommendations"],

            0

        )


    def test_target_date(self):

        result = generate_revision_plan(

            self.analysis,

            start_date=date(2027, 1, 10)

        )

        self.assertEqual(

            result["recommendations"][0]["target_date"],

            "2027-01-11"

        )


    def test_invalid_planning_days(self):

        with self.assertRaises(ValueError):

            generate_revision_plan(

                self.analysis,

                planning_days=0

            )


if __name__ == "__main__":

    unittest.main(verbosity=2)