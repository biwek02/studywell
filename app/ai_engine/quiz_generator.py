import random
import re

from app.ai_engine.concept_extractor import (
    extract_concepts
)


# ============================================================
# STUDYAI — AUTOMATIC QUIZ GENERATOR
# ============================================================

DEFAULT_QUESTION_COUNT = 5

MAX_QUESTION_COUNT = 20


# ============================================================
# SUPPORTED QUESTION TYPES
# ============================================================

QUESTION_TYPES = [

    "multiple_choice",

    "true_false",

    "fill_blank"

]


# ============================================================
# NORMALIZE TEXT
# ============================================================

def normalize_text(text):

    return re.sub(
        r"\s+",
        " ",
        text.strip()
    ).casefold()


# ============================================================
# DETERMINE QUESTION DIFFICULTY
# ============================================================

def determine_difficulty(question_type):

    difficulty_map = {

        "true_false": 1,

        "multiple_choice": 2,

        "fill_blank": 3

    }

    return difficulty_map.get(
        question_type,
        2
    )


# ============================================================
# GENERATE DISTRACTOR OPTIONS
# ============================================================

def get_distractors(
    target,
    concepts,
    rng,
    count=3
):

    correct_answer = normalize_text(
        target["concept"]
    )

    correct_definition = normalize_text(
        target["definition"]
    )

    candidates = []

    seen = set()

    for item in concepts:

        candidate = item["concept"]

        normalized_candidate = normalize_text(
            candidate
        )

        if normalized_candidate == correct_answer:

            continue

        if normalized_candidate in seen:

            continue

        if normalized_candidate in correct_definition:

            continue

        if normalize_text(
            item["definition"]
        ) == correct_definition:

            continue

        if (
            correct_answer in normalized_candidate
            or normalized_candidate in correct_answer
        ):

            continue

        candidates.append(candidate)

        seen.add(normalized_candidate)

    rng.shuffle(candidates)

    return candidates[:count]


# ============================================================
# MULTIPLE CHOICE QUESTIONS
# ============================================================

def generate_multiple_choice(
    target,
    concepts,
    rng
):

    distractors = get_distractors(

        target=target,

        concepts=concepts,

        rng=rng,

        count=3

    )

    if len(distractors) < 3:

        return None

    correct_answer = target["concept"]

    options = distractors + [
        correct_answer
    ]

    rng.shuffle(options)

    question_text = (

        "According to your study material, "
        "which concept matches the following description?\n\n"

        f"{target['relation']} "
        f"{target['definition']}"

    )

    return {

        "question_type": "multiple_choice",

        "question_text": question_text,

        "options": options,

        "correct_answer": correct_answer,

        "concept": target["concept"],

        "difficulty": 2,

        "source_sentence": target[
            "source_sentence"
        ],

        "explanation": (
            "Your study material states: "
            + target["source_sentence"]
        )

    }


# ============================================================
# FILL IN THE BLANK QUESTIONS
# ============================================================

def generate_fill_blank(target):

    concept = target["concept"]

    sentence = target["source_sentence"]

    pattern = (
        rf"(?<!\w){re.escape(concept)}(?!\w)"
    )

    question_sentence, replacements = re.subn(

        pattern,

        "__________",

        sentence,

        count=1,

        flags=re.IGNORECASE

    )

    if replacements != 1:

        return None

    if re.search(
        pattern,
        question_sentence,
        re.IGNORECASE
    ):

        return None

    question_text = (

        "Complete the following statement "
        "using the missing concept:\n\n"

        + question_sentence

    )

    return {

        "question_type": "fill_blank",

        "question_text": question_text,

        "options": [],

        "correct_answer": concept,

        "concept": concept,

        "difficulty": 3,

        "source_sentence": sentence,

        "explanation": (
            "The original statement is: "
            + sentence
        )

    }


# ============================================================
# TRUE / FALSE SOURCE-MATCHING QUESTIONS
# ============================================================

def generate_true_false(
    target,
    concepts,
    rng
):

    alternatives = get_distractors(

        target=target,

        concepts=concepts,

        rng=rng,

        count=1

    )

    if not alternatives:

        return None

    is_correct = rng.choice(
        [True, False]
    )

    displayed_concept = (
        target["concept"]
        if is_correct
        else alternatives[0]
    )

    description = (
        f"{target['relation']} "
        f"{target['definition']}"
    )

    question_text = (

        "True or False: Does this pairing match "
        "the extracted definition in your study material?\n\n"

        f"Concept: {displayed_concept}\n"

        f"Description: {description}"

    )

    correct_answer = (
        "True"
        if is_correct
        else "False"
    )

    return {

        "question_type": "true_false",

        "question_text": question_text,

        "options": [
            "True",
            "False"
        ],

        "correct_answer": correct_answer,

        "concept": target["concept"],

        "difficulty": 1,

        "source_sentence": target[
            "source_sentence"
        ],

        "explanation": (

            f"The matching concept is "
            f"{target['concept']}. "

            f"Source: {target['source_sentence']}"

        )

    }


# ============================================================
# QUESTION VALIDATION
# ============================================================

def validate_question(question):

    if not isinstance(question, dict):

        return False

    required_fields = [

        "question_type",

        "question_text",

        "options",

        "correct_answer",

        "concept",

        "source_sentence",

        "explanation",

        "difficulty"

    ]

    for field in required_fields:

        if field not in question:

            return False

    if question["question_type"] not in QUESTION_TYPES:

        return False

    if not question["question_text"].strip():

        return False

    if not question["correct_answer"].strip():

        return False

    if not question["source_sentence"].strip():

        return False

    if len(question["question_text"]) > 1000:

        return False

    if question["question_type"] == "multiple_choice":

        options = question["options"]

        if len(options) != 4:

            return False

        normalized_options = {

            normalize_text(option)

            for option in options

        }

        if len(normalized_options) != 4:

            return False

        if question["correct_answer"] not in options:

            return False

    elif question["question_type"] == "true_false":

        if question["correct_answer"] not in (
            "True",
            "False"
        ):

            return False

        if question["options"] != [
            "True",
            "False"
        ]:

            return False

    elif question["question_type"] == "fill_blank":

        if "__________" not in question["question_text"]:

            return False

        if question["options"]:

            return False

    return True


# ============================================================
# MAIN INTELLIGENT QUIZ GENERATOR
# ============================================================

def generate_quiz(
    text,
    question_count=DEFAULT_QUESTION_COUNT,
    question_types=None,
    seed=None
):

    if not isinstance(question_count, int):

        raise ValueError(
            "Question count must be an integer."
        )

    if not 1 <= question_count <= MAX_QUESTION_COUNT:

        raise ValueError(
            "Question count must be between 1 and 20."
        )

    if question_types is None:

        question_types = QUESTION_TYPES.copy()

    if not isinstance(
        question_types,
        (list, tuple)
    ):

        raise ValueError(
            "Question types must be a list."
        )

    if not question_types:

        raise ValueError(
            "Select at least one question type."
        )

    for question_type in question_types:

        if question_type not in QUESTION_TYPES:

            raise ValueError(
                "Unsupported question type."
            )

    rng = random.Random(seed)

    concepts = extract_concepts(
        text
    )

    if not concepts:

        return {

            "success": False,

            "questions": [],

            "total_questions": 0,

            "concept_count": 0,

            "message": (
                "Not enough clear academic definitions "
                "were found in the study material."
            )

        }

    questions = []

    used_questions = set()

    # Prefer important concepts while allowing variation

    concept_pool = concepts[
        :max(question_count * 3, 10)
    ]

    rng.shuffle(concept_pool)

    # Generate at most one question per concept

    for index, target in enumerate(concept_pool):

        if len(questions) >= question_count:

            break

        preferred_index = (
            index % len(question_types)
        )

        preferred_type = question_types[
            preferred_index
        ]

        remaining_types = [

            item for item in question_types

            if item != preferred_type

        ]

        rng.shuffle(remaining_types)

        available_types = [

            preferred_type,

            *remaining_types

        ]

        for question_type in available_types:

            if question_type == "multiple_choice":

                question = generate_multiple_choice(

                    target,

                    concepts,

                    rng

                )

            elif question_type == "true_false":

                question = generate_true_false(

                    target,

                    concepts,

                    rng

                )

            else:

                question = generate_fill_blank(
                    target
                )

            if not validate_question(question):

                continue

            normalized_question = normalize_text(
                question["question_text"]
            )

            if normalized_question in used_questions:

                continue

            question["question_number"] = (
                len(questions) + 1
            )

            questions.append(question)

            used_questions.add(
                normalized_question
            )

            break

    return {

        "success": len(questions) > 0,

        "requested_questions": question_count,

        "total_questions": len(questions),

        "concept_count": len(concepts),

        "questions": questions,

        "message": (

            "Quiz generated successfully."

            if len(questions) == question_count

            else

            "Limited questions generated based "
            "on available study content."

        )

    }