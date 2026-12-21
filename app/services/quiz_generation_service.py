from app.models import Topic

from app.ownership.service import owned_query

from app.services.material_service import (
    get_topic_quiz_content
)

from app.ai_engine.quiz_generator import (
    generate_quiz
)


# ============================================================
# GENERATE QUIZ FROM A LEARNING TOPIC
# ============================================================

def generate_topic_quiz(
    topic_id,
    question_count=5,
    question_types=None,
    seed=None
):

    topic = owned_query(Topic).filter_by(
        id=topic_id
    ).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    content_data = get_topic_quiz_content(
        topic_id=topic.id,
        max_characters=30000
    )

    if not content_data["available"]:

        return {
            "success": False,
            "topic_id": topic.id,
            "topic_title": topic.title,
            "total_questions": 0,
            "questions": [],
            "message": (
                "No eligible study material found. "
                "Upload a PDF or enter study notes."
            )
        }

    result = generate_quiz(
        text=content_data["content"],
        question_count=question_count,
        question_types=question_types,
        seed=seed
    )

    result["topic_id"] = topic.id

    result["topic_title"] = topic.title

    result["course_id"] = topic.course_id

    result["material_ids"] = content_data[
        "material_ids"
    ]

    result["material_count"] = content_data[
        "material_count"
    ]

    result["source_word_count"] = content_data[
        "word_count"
    ]

    return result


# ============================================================
# CHECK OPTIONAL QUIZ AVAILABILITY
# ============================================================

def check_quiz_availability(topic_id):

    topic = owned_query(Topic).filter_by(
        id=topic_id
    ).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    content_data = get_topic_quiz_content(
        topic.id
    )

    if not content_data["available"]:

        return {
            "available": False,
            "required": False,
            "message": (
                "No eligible study materials available."
            )
        }

    result = generate_quiz(
        text=content_data["content"],
        question_count=1,
        seed=1
    )

    return {
        "available": result["success"],
        "required": False,
        "topic_id": topic.id,
        "topic_title": topic.title,
        "material_count": content_data[
            "material_count"
        ],
        "message": (
            "Would you like to test your understanding?"
            if result["success"]
            else
            "More study content is needed."
        )
    }


# ============================================================
# REMOVE ANSWERS BEFORE SENDING QUESTIONS TO STUDENTS
# ============================================================

def build_public_questions(questions):

    return [
        {
            "question_number": question[
                "question_number"
            ],

            "question_text": question[
                "question_text"
            ],

            "question_type": question[
                "question_type"
            ],

            "options": question["options"],

            "difficulty": question[
                "difficulty"
            ]
        }

        for question in questions
    ]