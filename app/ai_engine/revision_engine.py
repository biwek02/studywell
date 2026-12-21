from datetime import date, timedelta


def generate_revision_plan(
    analysis,
    max_daily_minutes=90,
    planning_days=7,
    start_date=None
):

    if max_daily_minutes < 15:

        raise ValueError(
            "Daily revision time must be at least 15 minutes."
        )

    if not 1 <= planning_days <= 30:

        raise ValueError(
            "Planning days must be between 1 and 30."
        )

    start_date = start_date or date.today()

    weak_topics = sorted(

        analysis.get("weak_topics", []),

        key=lambda item: item["revision_priority"],

        reverse=True

    )

    recommendations = []

    unscheduled = []

    total_minutes = 0

    remaining_capacity = (

        max_daily_minutes * planning_days

    )

    for topic in weak_topics:

        minutes = int(

            topic["recommended_minutes"]

        )

        if minutes <= 0:

            continue

        if minutes > remaining_capacity:

            unscheduled.append({

                "concept": topic["concept"],

                "minutes": minutes,

                "reason": "Revision time budget exceeded."

            })

            continue

        accuracy = topic["accuracy"]

        if accuracy is None:

            continue

        if accuracy < 40:

            urgency = "high"

            target_days = 1

        elif accuracy < 60:

            urgency = "medium"

            target_days = 3

        else:

            urgency = "low"

            target_days = 7

        target_days = min(
            target_days,
            planning_days - 1
        )

        target_date = start_date + timedelta(

            days=target_days

        )

        recommendations.append({

            "topic_id": analysis.get("topic_id"),

            "concept": topic["concept"],

            "title": (

                f"Revision: {topic['concept']}"

            ),

            "task_type": "revision",

            "accuracy": accuracy,

            "estimated_minutes": minutes,

            "priority": topic["revision_priority"],

            "urgency": urgency,

            "target_date": target_date.isoformat(),

            "reason": (

                f"Recent quiz accuracy was {accuracy}%."

            )

        })

        total_minutes += minutes

        remaining_capacity -= minutes

    return {

        "total_recommendations": len(
            recommendations
        ),

        "total_revision_minutes": total_minutes,

        "unscheduled_minutes": sum(

            item["minutes"]

            for item in unscheduled

        ),

        "recommendations": recommendations,

        "unscheduled": unscheduled,

        "planning_days": planning_days,

        "max_daily_minutes": max_daily_minutes

    }