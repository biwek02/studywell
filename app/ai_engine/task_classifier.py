import re


# Keep the existing task types so saved tasks and the scheduler remain compatible.
TASK_KEYWORDS = {
    "exam": ["final exam", "midterm", "exam", "examination", "test"],
    "quiz": ["quiz", "assessment"],
    "homework": ["homework", "problem set", "exercise"],
    "project": ["project", "presentation", "research paper"],
    "assignment": [
        "assignment", "essay", "report", "submission",
        "discussion board", "discussion post", "discussion",
        "required replies", "reply to topic", "speech", "outline",
        "manuscript", "academic integrity and identity verification"
    ],
    "lab": ["laboratory", "lab"],
    "reading": ["reading", "read chapter"],
    "revision": ["revision", "review", "practice"]
}


def classify_task(text):
    for category, keywords in TASK_KEYWORDS.items():
        for keyword in keywords:
            pattern = r"\b" + re.escape(keyword) + r"s?\b"
            if re.search(pattern, text, re.IGNORECASE):
                return category
    return None


def extract_task_title(text):
    text = re.sub(r"\s+", " ", text or "").strip(" -•\t")
    # Colons inside titles such as "Module 01: Chapter 1 Quiz"
    # are meaningful and must not be removed.
    title = re.split(
        r"\b(?:is due|is scheduled|is on|due on|due by|"
        r"scheduled for|covering|due)\b",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0].strip(" ,.-:;")
    return (title or text)[:200]
