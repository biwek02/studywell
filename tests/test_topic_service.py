from flask import Flask

from app.extensions import db

from app.models import Course, Topic

from app.services.topic_service import (
    create_topic,
    update_topic_progress,
    get_topic_statistics,
    get_course_topics,
    delete_topic
)


def run_tests():

    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False
    )

    db.init_app(app)

    with app.app_context():

        assert db.engine.url.database == ":memory:"

        db.create_all()

        course = Course(
            name="Calculus II",
            code="MTH264",
            credits=4,
            difficulty=4
        )

        db.session.add(course)

        db.session.commit()

        topic = create_topic(
            course_id=course.id,
            title="Power Series",
            estimated_minutes=50,
            difficulty=4
        )

        assert topic.title == "Power Series"

        assert topic.progress_percentage == 0

        print("PASS: Topic created")

        assert topic.quiz_score is None

        assert topic.knowledge_status == "Not Assessed"

        print("PASS: Optional quiz protected")

        update_topic_progress(
            topic.id,
            20
        )

        assert topic.completed_minutes == 20

        assert topic.progress_percentage == 40

        assert topic.study_status == "In Progress"

        print("PASS: Partial progress recorded")

        update_topic_progress(
            topic.id,
            30
        )

        assert topic.completed is True

        assert topic.progress_percentage == 100

        assert topic.remaining_minutes == 0

        print("PASS: Automatic topic completion")

        assert topic.quiz_score is None

        assert topic.completed is True

        print("PASS: Completion without quiz allowed")

        create_topic(
            course_id=course.id,
            title="Taylor Series",
            estimated_minutes=60,
            difficulty=4
        )

        topics = get_course_topics(course.id)

        assert len(topics) == 2

        print("PASS: Multiple topics supported")

        try:

            create_topic(
                course_id=course.id,
                title="Power Series"
            )

        except ValueError:

            print("PASS: Duplicate topic rejected")

        else:

            raise AssertionError(
                "Duplicate topic accepted"
            )

        stats = get_topic_statistics(course.id)

        assert stats["total_topics"] == 2

        assert stats["completed_topics"] == 1

        assert stats["completion_rate"] == 50

        assert stats["average_quiz_score"] is None

        print("PASS: Topic statistics calculated")

        print("\n============================")
        print("TOPIC PROGRESS REPORT")
        print("============================")

        for item in topics:

            print(
                item.title,
                "|",
                item.study_status,
                "|",
                item.progress_percentage,
                "%",
                "|",
                item.knowledge_status
            )

        print("\nStatistics:", stats)

        delete_topic(topic.id)

        assert Topic.query.count() == 1

        print("\nPASS: Topic deletion")

        print("\nALL TOPIC TESTS PASSED")


if __name__ == "__main__":

    run_tests()