import re


TASK_KEYWORDS = {
    "exam": [
        "final exam",
        "midterm",
        "exam",
        "examination",
        "test"
    ],

    "quiz": [
        "quiz",
        "assessment"
    ],

    "homework": [
        "homework",
        "problem set",
        "exercise"
    ],

    "project": [
        "project",
        "presentation",
        "research paper"
    ],

    "assignment": [
        "assignment",
        "essay",
        "report",
        "submission"
    ],

    "lab": [
        "laboratory",
        "lab"
    ],

    "reading": [
        "reading",
        "read chapter"
    ],

    "revision": [
        "revision",
        "review",
        "practice"
    ]
}


def classify_task(text):

    for category, keywords in TASK_KEYWORDS.items():

        for keyword in keywords:

            pattern = (
                r"\b" + re.escape(keyword) + r"\b"
            )

            if re.search(
                pattern,
                text,
                re.IGNORECASE
            ):
                return category

    return None


def extract_task_title(text):

    text = text.strip(" -•\t")

    title = re.split(
        r"\b(?:is due|is scheduled|is on|"
        r"due on|scheduled for|covering|due)\b|:",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    title = title.strip(" ,.-")

    return (title or text)[:200]