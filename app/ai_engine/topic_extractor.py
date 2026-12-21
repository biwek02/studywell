import re

from app.ai_engine.text_processor import (
    split_academic_lines
)


def extract_topics(text):

    topics = []
    collecting = False

    for line in split_academic_lines(text):

        heading = re.match(
            r"^(topics(?: covered)?|chapters|"
            r"course topics|study topics)\s*:\s*(.*)$",
            line,
            re.IGNORECASE
        )

        if heading:

            collecting = True

            remaining = heading.group(2).strip()

            if remaining:
                topics.extend(
                    re.split(r"[,;]", remaining)
                )

            continue

        if collecting:

            if re.search(
                r"\b(homework|exam|quiz|assignment|"
                r"deadline|grading|policy|requires)\b",
                line,
                re.IGNORECASE
            ):
                collecting = False

            elif line.endswith(":"):
                collecting = False

            else:
                topics.extend(
                    re.split(r"[,;]", line)
                )

        covered = re.search(
            r"\bcovering\s+(.+)",
            line,
            re.IGNORECASE
        )

        if covered:

            topics.extend(
                re.split(
                    r",|;|\band\b",
                    covered.group(1)
                )
            )

    cleaned = []

    for topic in topics:

        topic = topic.strip(" .-•\t")

        if (
            2 <= len(topic) <= 150
            and topic.lower() not in [
                t.lower() for t in cleaned
            ]
        ):
            cleaned.append(topic)

    return cleaned[:100]