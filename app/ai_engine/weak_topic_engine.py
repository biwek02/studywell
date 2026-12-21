def classify_concept(
    answered,
    accuracy,
    unanswered,
    threshold=70
):

    if answered == 0:

        return "not_assessed"

    if answered < 2:

        return "limited_evidence"

    if accuracy < threshold:

        return "needs_revision"

    if unanswered > 0:

        return "needs_more_practice"

    return "strong"


def calculate_revision_priority(
    answered,
    accuracy,
    unanswered,
    incorrect
):

    if answered == 0:

        return 0

    weakness = 100 - accuracy

    priority = (

        weakness * 0.75

        + min(incorrect * 5, 20)

        + min(unanswered * 2, 5)

    )

    return round(
        min(100, priority),
        1
    )


def recommend_revision_minutes(status, accuracy):

    if status == "needs_revision":

        if accuracy < 40:

            return 45

        elif accuracy < 60:

            return 30

        else:

            return 20

    if status in (

        "limited_evidence",

        "needs_more_practice"

    ):

        return 15

    return 0


def analyze_weak_topics(
    records,
    threshold=70
):

    if not 0 <= threshold <= 100:

        raise ValueError(
            "Invalid performance threshold."
        )

    concepts = {}

    for record in records:

        concept = (

            record.get("concept") or "General Review"

        ).strip()

        concept = concept or "General Review"

        if concept not in concepts:

            concepts[concept] = {

                "concept": concept,

                "total_questions": 0,

                "correct": 0,

                "incorrect": 0,

                "unanswered": 0

            }

        current = concepts[concept]

        current["total_questions"] += 1

        if not record.get("is_answered"):

            current["unanswered"] += 1

        elif record.get("is_correct"):

            current["correct"] += 1

        else:

            current["incorrect"] += 1

    results = []

    for concept, data in concepts.items():

        answered = (

            data["correct"]

            + data["incorrect"]

        )

        accuracy = (

            round(

                data["correct"] / answered * 100,

                2

            )

            if answered > 0

            else None

        )

        status = classify_concept(

            answered,

            accuracy or 0,

            data["unanswered"],

            threshold

        )

        priority = calculate_revision_priority(

            answered,

            accuracy or 0,

            data["unanswered"],

            data["incorrect"]

        )

        revision_minutes = recommend_revision_minutes(

            status,

            accuracy or 0

        )

        data.update({

            "answered": answered,

            "accuracy": accuracy,

            "status": status,

            "revision_priority": priority,

            "recommended_minutes": revision_minutes,

            "needs_revision": (

                status == "needs_revision"

            )

        })

        results.append(data)

    results.sort(

        key=lambda item: item["revision_priority"],

        reverse=True

    )

    weak_topics = [

        item

        for item in results

        if item["needs_revision"]

    ]

    strong_topics = [

        item

        for item in results

        if item["status"] == "strong"

    ]

    return {

        "total_concepts": len(results),

        "weak_concepts": len(weak_topics),

        "strong_concepts": len(strong_topics),

        "recommended_revision_minutes": sum(

            item["recommended_minutes"]

            for item in weak_topics

        ),

        "concepts": results,

        "weak_topics": weak_topics,

        "strong_topics": strong_topics

    }