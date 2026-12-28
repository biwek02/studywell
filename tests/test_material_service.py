from io import BytesIO

import pymupdf as fitz

from flask import Flask

from werkzeug.datastructures import FileStorage

from app.extensions import db

from app.models import (
    Course,
    Topic,
    StudyMaterial
)

from app.services.material_service import (
    add_manual_material,
    upload_pdf_material,
    get_topic_materials,
    get_material_statistics,
    get_topic_quiz_content,
    delete_material
)


# ============================================================
# CREATE TEMPORARY TEST PDF
# ============================================================

def create_test_pdf():

    with fitz.open() as document:

        page = document.new_page()

        text = (
            "Binary Search Trees\n\n"
            "A binary search tree is a hierarchical "
            "data structure.\n"
            "Each node contains a value and references "
            "to child nodes.\n"
            "The left subtree contains smaller values.\n"
            "The right subtree contains larger values.\n"
            "Searching begins at the root node and "
            "continues through the tree.\n"
            "Balanced trees can provide efficient "
            "search operations.\n"
        )

        page.insert_textbox(
            fitz.Rect(
                50,
                50,
                550,
                750
            ),
            text,
            fontsize=12
        )

        pdf_data = document.tobytes()

    return FileStorage(

        stream=BytesIO(pdf_data),

        filename="binary_search_trees.pdf",

        content_type="application/pdf"

    )


# ============================================================
# RUN AUTOMATED TESTS
# ============================================================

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

        print("\nStarting material service tests\n")

        # Create course

        course = Course(

            name="Data Structures",

            code="CSC223",

            credits=4,

            difficulty=4

        )

        db.session.add(course)

        db.session.commit()

        print("PASS: Course created")

        # Create topic

        topic = Topic(

            course_id=course.id,

            title="Binary Search Trees",

            estimated_minutes=90,

            difficulty=4

        )

        db.session.add(topic)

        db.session.commit()

        print("PASS: Learning topic created")

        # Create manual notes

        notes = """

        Binary search trees organize information
        using a hierarchical structure.

        Every node contains a value.

        Values smaller than the parent node
        are stored in the left subtree.

        Values larger than the parent node
        are stored in the right subtree.

        Balanced binary search trees allow
        efficient searching, insertion and deletion.

        The average search complexity can be
        logarithmic when the tree is balanced.

        """

        material = add_manual_material(

            topic_id=topic.id,

            title="Personal Study Notes",

            text=notes

        )

        assert material.id is not None

        assert material.word_count >= 50

        assert material.ready_for_quiz is True

        print("PASS: Manual study notes saved")

        print("PASS: Word count calculated")

        print("PASS: Quiz eligibility calculated")

        # Prevent duplicate notes

        try:

            add_manual_material(

                topic_id=topic.id,

                title="Duplicate Notes",

                text=notes

            )

            raise AssertionError(
                "Duplicate material was accepted."
            )

        except ValueError:

            print("PASS: Duplicate content rejected")

        # Upload PDF

        pdf_file = create_test_pdf()

        pdf_material = upload_pdf_material(

            topic_id=topic.id,

            title="Lecture PDF",

            file=pdf_file

        )

        assert pdf_material.page_count == 1

        assert pdf_material.word_count > 0

        assert pdf_material.material_type == "pdf"

        assert "Binary Search Trees" in (
            pdf_material.extracted_text
        )

        print("PASS: PDF uploaded")

        print("PASS: PDF text extracted")

        print("PASS: PDF page count calculated")

        # Verify material retrieval

        materials = get_topic_materials(
            topic.id
        )

        assert len(materials) == 2

        print("PASS: Multiple materials supported")

        # Verify statistics

        statistics = get_material_statistics(
            topic.id
        )

        assert statistics["total_materials"] == 2

        assert statistics["total_pdfs"] == 1

        assert statistics["total_notes"] == 1

        assert statistics["total_words"] > 0

        print("PASS: Statistics calculated")

        # Verify quiz preparation

        content = get_topic_quiz_content(
            topic.id
        )

        assert content["available"] is True

        assert content["word_count"] >= 50

        print("PASS: Quiz content prepared")

        # Verify invalid PDF rejection

        invalid_file = FileStorage(

            stream=BytesIO(
                b"This is not a valid PDF."
            ),

            filename="fake.pdf",

            content_type="application/pdf"

        )

        try:

            upload_pdf_material(

                topic_id=topic.id,

                title="Invalid PDF",

                file=invalid_file

            )

            raise AssertionError(
                "Invalid PDF was accepted."
            )

        except ValueError:

            print("PASS: Invalid PDF rejected")

        # Verify empty notes rejection

        try:

            add_manual_material(

                topic_id=topic.id,

                title="Empty Notes",

                text=""

            )

            raise AssertionError(
                "Empty notes were accepted."
            )

        except ValueError:

            print("PASS: Empty notes rejected")

        # Verify deletion

        delete_material(
            material.id
        )

        assert StudyMaterial.query.count() == 1

        print("PASS: Study material deleted")

        print("\n====================================")

        print("ALL STUDY MATERIAL TESTS PASSED")

        print("====================================\n")


if __name__ == "__main__":

    run_tests()