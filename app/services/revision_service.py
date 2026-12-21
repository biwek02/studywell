from app.models import Topic

from app.ownership.service import owned_query

from app.services.weak_topic_service import (
    get_topic_performance
)

from app.ai_engine.revision_engine import (
    generate_revision_plan
)


# ============================================================
# GENERATE PERSONALIZED REVISION RECOMMENDATIONS
# ============================================================

def get_revision_recommendations(
    topic_id,
    max_daily_minutes=90,
    planning_days=7
):

    # Verify the learning topic belongs to the user.

    topic = owned_query(Topic).filter_by(
        id=topic_id
    ).first()

    if topic is None:

        raise ValueError(
            "Learning topic not found."
        )

    # Analyze quiz performance.

    analysis = get_topic_performance(
        topic.id
    )

    # Generate a personalized revision plan.

    plan = generate_revision_plan(

        analysis,

        max_daily_minutes=max_daily_minutes,

        planning_days=planning_days

    )

    plan["topic_id"] = topic.id

    plan["analyzed_attempts"] = analysis[
        "analyzed_attempts"
    ]

    return plan