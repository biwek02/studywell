from app.ai_engine.concept_extractor import (
    analyze_study_content,
    extract_concepts
)

from app.ai_engine.quiz_generator import (
    generate_quiz,
    validate_question
)

from app.services.quiz_generation_service import (
    build_public_questions
)


# ============================================================
# SAMPLE ACADEMIC CONTENT
# ============================================================

SAMPLE_CONTENT = """

A linked list is a linear data structure
containing a collection of connected nodes.

A stack is a data structure that follows
the Last In First Out principle.

A queue is a data structure that follows
the First In First Out principle.

A binary tree is a hierarchical data structure
where each node has at most two children.

An array is a collection of elements
stored in contiguous memory locations.

A hash table is a data structure
that associates keys with values.

Recursion is a programming technique
where a function calls itself.

An algorithm is a finite sequence
of instructions for solving a problem.

A graph is a collection of vertices
connected by edges.

A database is an organized collection
of structured information.

"""


# ============================================================
# RUN TESTS
# ============================================================

def run_tests():

    print("\nStarting StudyAI quiz engine tests\n")

    # --------------------------------------------------------
    # TEST 1 — CONTENT ANALYSIS
    # --------------------------------------------------------

    analysis = analyze_study_content(
        SAMPLE_CONTENT
    )

    assert analysis["word_count"] > 50

    assert analysis["sentence_count"] >= 8

    assert analysis["concept_count"] >= 8

    assert analysis["quiz_available"] is True

    print("PASS: Content analysis")


    # --------------------------------------------------------
    # TEST 2 — CONCEPT EXTRACTION
    # --------------------------------------------------------

    concepts = extract_concepts(
        SAMPLE_CONTENT
    )

    names = {

        concept["concept"].casefold()

        for concept in concepts

    }

    assert "linked list" in names

    assert "stack" in names

    assert "queue" in names

    print("PASS: Academic concept extraction")


    # --------------------------------------------------------
    # TEST 3 — QUIZ GENERATION
    # --------------------------------------------------------

    result = generate_quiz(

        SAMPLE_CONTENT,

        question_count=5,

        seed=42

    )

    assert result["success"] is True

    assert result["total_questions"] == 5

    print("PASS: Five questions generated")


    # --------------------------------------------------------
    # TEST 4 — QUESTION VALIDATION
    # --------------------------------------------------------

    for question in result["questions"]:

        assert validate_question(question)

    print("PASS: Question validation")


    # --------------------------------------------------------
    # TEST 5 — DUPLICATE PREVENTION
    # --------------------------------------------------------

    question_texts = {

        question["question_text"]

        for question in result["questions"]

    }

    assert len(question_texts) == 5

    print("PASS: Duplicate questions prevented")


    # --------------------------------------------------------
    # TEST 6 — MULTIPLE CHOICE
    # --------------------------------------------------------

    mcq_result = generate_quiz(

        SAMPLE_CONTENT,

        question_count=3,

        question_types=["multiple_choice"],

        seed=42

    )

    assert mcq_result["total_questions"] == 3

    for question in mcq_result["questions"]:

        assert len(question["options"]) == 4

        assert question["correct_answer"] in (
            question["options"]
        )

        assert len(set(question["options"])) == 4

    print("PASS: Multiple-choice generation")


    # --------------------------------------------------------
    # TEST 7 — TRUE / FALSE
    # --------------------------------------------------------

    tf_result = generate_quiz(

        SAMPLE_CONTENT,

        question_count=3,

        question_types=["true_false"],

        seed=42

    )

    assert tf_result["total_questions"] == 3

    for question in tf_result["questions"]:

        assert question["correct_answer"] in (
            "True",
            "False"
        )

    print("PASS: True/False generation")


    # --------------------------------------------------------
    # TEST 8 — FILL IN THE BLANK
    # --------------------------------------------------------

    blank_result = generate_quiz(

        SAMPLE_CONTENT,

        question_count=3,

        question_types=["fill_blank"],

        seed=42

    )

    assert blank_result["total_questions"] == 3

    for question in blank_result["questions"]:

        assert "__________" in question[
            "question_text"
        ]

    print("PASS: Fill-in-the-blank generation")


    # --------------------------------------------------------
    # TEST 9 — EMPTY CONTENT
    # --------------------------------------------------------

    empty_result = generate_quiz("")

    assert empty_result["success"] is False

    assert empty_result["total_questions"] == 0

    print("PASS: Empty content handled")


    # --------------------------------------------------------
    # TEST 10 — INVALID QUESTION COUNT
    # --------------------------------------------------------

    try:

        generate_quiz(

            SAMPLE_CONTENT,

            question_count=100

        )

        raise AssertionError(
            "Invalid question count accepted."
        )

    except ValueError:

        print("PASS: Invalid question count rejected")


    # --------------------------------------------------------
    # TEST 11 — ANSWER PROTECTION
    # --------------------------------------------------------

    public_questions = build_public_questions(
        result["questions"]
    )

    for question in public_questions:

        assert "correct_answer" not in question

        assert "explanation" not in question

        assert "concept" not in question

        assert "source_sentence" not in question

    print("PASS: Answers excluded from public data")


    # --------------------------------------------------------
    # TEST 12 — LIMITED CONTENT
    # --------------------------------------------------------

    limited_result = generate_quiz(

        "A stack is a data structure following "
        "the Last In First Out principle.",

        question_count=5,

        seed=42

    )

    assert limited_result["total_questions"] == 1

    print("PASS: Insufficient content handled")


    # --------------------------------------------------------
    # DISPLAY EXTRACTED CONCEPTS
    # --------------------------------------------------------

    print("\n====================================")

    print("EXTRACTED ACADEMIC CONCEPTS")

    print("====================================")

    for concept in concepts:

        print(

            concept["concept"],

            "— Score:",

            concept["importance_score"]

        )


    # --------------------------------------------------------
    # DISPLAY GENERATED QUESTIONS
    # --------------------------------------------------------

    print("\n====================================")

    print("GENERATED PRACTICE QUIZ")

    print("====================================")

    for question in result["questions"]:

        print(

            "\nQuestion",

            question["question_number"]

        )

        print(

            "Type:",

            question["question_type"]

        )

        print(

            question["question_text"]

        )

        for index, option in enumerate(
            question["options"]
        ):

            print(

                f"{chr(65 + index)}. {option}"

            )

        # Test terminal only

        print(

            "Correct Answer:",

            question["correct_answer"]

        )

        print(

            "Explanation:",

            question["explanation"]

        )

    print("\n====================================")

    print("ALL QUIZ ENGINE TESTS PASSED")

    print("====================================\n")


if __name__ == "__main__":

    run_tests()