import re


BASE_MINUTES = {
    "exam": 180,
    "quiz": 45,
    "homework": 60,
    "assignment": 90,
    "project": 180,
    "lab": 90,
    "reading": 30,
    "revision": 45,
    "study": 45
}


def estimate_duration(
    task_type,
    difficulty=3,
    text=""
):

    explicit = re.search(
        r"(\d+(?:\.\d+)?)\s*"
        r"(minutes?|mins?|hours?|hrs?)\b",
        text,
        re.IGNORECASE
    )

    if explicit:

        value = float(explicit.group(1))
        unit = explicit.group(2).lower()

        if unit.startswith(("hour", "hr")):
            value *= 60

        return max(5, min(1440, round(value)))

    base = BASE_MINUTES.get(task_type, 45)

    difficulty = max(1, min(5, difficulty))

    multiplier = 0.7 + difficulty * 0.1

    estimated = base * multiplier

    return max(
        15,
        round(estimated / 5) * 5
    )