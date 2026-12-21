from functools import lru_cache

from app.ai_engine.text_processor import (
    clean_text,
    split_academic_lines
)

from app.ai_engine.date_extractor import (
    extract_dates
)

from app.ai_engine.task_classifier import (
    classify_task,
    extract_task_title
)

from app.ai_engine.topic_extractor import (
    extract_topics
)

from app.ai_engine.duration_estimator import (
    estimate_duration
)


@lru_cache(maxsize=1)
def load_nlp():

    try:

        import spacy

        return spacy.load("en_core_web_sm")

    except (ImportError, OSError):

        return None


def analyze_syllabus(
    text,
    difficulty=3,
    academic_year=None
):

    text = clean_text(text)

    lines = split_academic_lines(text)

    tasks = []
    seen = set()

    nlp = load_nlp()

    detected_dates = extract_dates(
        text,
        academic_year
    )

    nlp_dates = []

    if nlp:

        document = nlp(text[:50000])

        nlp_dates = list(dict.fromkeys(
            entity.text
            for entity in document.ents
            if entity.label_ == "DATE"
        ))

    for line in lines:

        task_type = classify_task(line)

        if not task_type:
            continue

        dates = extract_dates(
            line,
            academic_year
        )

        if not dates:
            continue

        title = extract_task_title(line)

        due_date = dates[0]["date"]

        key = (
            title.lower(),
            due_date,
            dates[0]["original"].lower()
        )

        if key in seen:
            continue

        seen.add(key)

        duration = estimate_duration(
            task_type,
            difficulty,
            line
        )

        tasks.append({
            "title": title,
            "task_type": task_type,
            "due_date": due_date,
            "original_date": dates[0]["original"],
            "estimated_minutes": duration,
            "description": line,
            "needs_review": True
        })

    topics = extract_topics(text)

    return {
        "engine": (
            "NLP + Rule-Based"
            if nlp
            else "Rule-Based"
        ),

        "tasks": tasks,
        "topics": topics,
        "dates": detected_dates,
        "nlp_dates": nlp_dates,

        "summary": {
            "total_tasks": len(tasks),
            "total_topics": len(topics),
            "total_dates": len(detected_dates),
            "total_minutes": sum(
                task["estimated_minutes"]
                for task in tasks
            )
        }
    }