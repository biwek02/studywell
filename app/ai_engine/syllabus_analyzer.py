import logging
import re
from functools import lru_cache

from app.ai_engine.text_processor import clean_text, split_academic_lines
from app.ai_engine.date_extractor import extract_dates
from app.ai_engine.task_classifier import classify_task, extract_task_title
from app.ai_engine.topic_extractor import extract_topics
from app.ai_engine.duration_estimator import estimate_duration


logger = logging.getLogger(__name__)

CANVAS_LINK = re.compile(
    r"\(?https?://[^\s()]+/assignments/(\d+)\)?",
    re.IGNORECASE
)
CANVAS_HEADING = re.compile(
    r"^course\s+summary\s*:?\s*$|^date\s+details\s+due\s*$",
    re.IGNORECASE
)
TASK_PREFIX = re.compile(
    r"\b(?:module\s*\d+|week\s*\d+|getting started|"
    r"(?:[A-Z]{2,}\s*\d+\s+)?final exam|midterm|"
    r"chapter\s*\d+\s+quiz)\b",
    re.IGNORECASE
)
ADMINISTRATIVE = re.compile(
    r"withdrawal date|refund date|nvrk|course syllabus",
    re.IGNORECASE
)
NOISE = re.compile(
    r"^\s*(?:date|details|due|date\s+details\s+due|"
    r"\d+/\d+|due by\s+\d{1,2}:\d{2})\s*$|"
    r"^https?://|^\d{1,2}/\d{1,2}/\d{2,4},\s*\d|"
    r"^syllabus for\s*\(",
    re.IGNORECASE
)
PRINT_HEADER = re.compile(
    r"^\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}",
    re.IGNORECASE
)



@lru_cache(maxsize=1)
def load_nlp():
    try:
        import spacy
        return spacy.load("en_core_web_sm")
    except Exception:
        logger.warning("spaCy unavailable; using rule-based analysis.", exc_info=True)
        return None


def _title(line, dates):
    text = line
    for item in dates:
        text = text.replace(item["original"], " ", 1)
    text = re.sub(r"\bdue\s*(?:by|on)?\s*\d{1,2}:\d{2}\b", "", text, flags=re.I)
    text = re.sub(
        r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s*(?=\s|$)",
        "", text, flags=re.I
    )
    text = re.sub(r"^[\s,;:•\-]+", "", text)
    text = re.sub(r"\b(?:on|at|by)\s*[.,;:]?\s*$", "", text, flags=re.I)
    return extract_task_title(text)


def _canvas_rows(lines, academic_year):
    # A Canvas course summary includes assignment links. Use those
    # links to delimit title blocks, not to guess shared dates.
    block = []
    in_summary = False

    for line in lines:
        if CANVAS_HEADING.match(line):
            in_summary = True
            continue
        if not in_summary:
            continue
        if NOISE.search(line) or PRINT_HEADER.search(line):
            continue

        link = CANVAS_LINK.search(line)

        if link:
            before = line[:link.start()].strip()
            if before:
                block.append(before)
            if block:
                # Ignore orphan dates and OCR icon noise preceding a title.
                start = next(
                    (i for i, part in enumerate(block)
                     if TASK_PREFIX.search(part)),
                    None
                )
                if start is not None:
                    block = block[start:]

                title_parts = []
                inline_dates = []
                for part in block:
                    found = extract_dates(part, academic_year)
                    # Only a date written on an actual task-title line is
                    # a reliable match in the flattened Canvas text.
                    if found and classify_task(part):
                        inline_dates.extend(found)
                    for item in found:
                        part = part.replace(item["original"], " ", 1)
                    part = re.sub(
                        r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),",
                        "", part, flags=re.I
                    ).strip()
                    part = re.sub(r"^\W+", "", part).strip()
                    if part and not re.fullmatch(r"(?:ja|jm|oa|\d+)", part, re.I):
                        title_parts.append(part)

                title = " ".join(title_parts)
                title = re.sub(
                    r"^.*?(?=\b(?:module\s*\d+|getting started|"
                    r"(?:[A-Z]{2,}\s*\d+\s+)?final exam)\b)",
                    "", title, count=1, flags=re.I
                ) if TASK_PREFIX.search(title) else title
                title = re.sub(r"\bdue by\s+\d{1,2}:\d{2}\b", "", title, flags=re.I).strip()
                title = re.sub(r"\s+(?:[_|]+\s*)?(?:ja|jm)\s*$|\s+\|\s*$", "", title, flags=re.I).strip()
                if classify_task(title) and not ADMINISTRATIVE.search(title):
                    # A date can be a visual column shared by several
                    # assignments; do not transfer it to neighboring rows.
                    unique_dates = {d["date"] for d in inline_dates if d["date"]}
                    selected = inline_dates[0] if len(unique_dates) == 1 and len(inline_dates) == 1 else None
                    yield title, selected, title
            block = []
            continue

        if not NOISE.search(line):
            block.append(line)

        # Bound malformed blocks without accumulating a whole document.
        if len(block) > 12:
            block = block[-12:]


def analyze_syllabus(text, difficulty=3, academic_year=None):
    text = clean_text(text or "")
    lines = split_academic_lines(text)
    tasks = []
    seen = set()

    detected_dates = extract_dates(text, academic_year)
    nlp_dates = []
    nlp_used = False
    nlp = load_nlp()

    if nlp is not None:
        try:
            document = nlp(text[:50000])
            nlp_dates = list(dict.fromkeys(
                entity.text for entity in document.ents if entity.label_ == "DATE"
            ))
            nlp_used = True
        except Exception:
            logger.warning("NLP analysis failed; continuing with rules.", exc_info=True)

    def add_task(title, deadline, description):
        title = extract_task_title(title)
        task_type = classify_task(title) or classify_task(description)
        if not title or not task_type or ADMINISTRATIVE.search(title):
            return
        due_date = deadline["date"] if deadline else None
        key = (title.casefold(), due_date)
        if key in seen:
            return
        seen.add(key)
        tasks.append({
            "title": title,
            "task_type": task_type,
            "due_date": due_date,
            "original_date": deadline["original"] if deadline else "",
            "estimated_minutes": estimate_duration(task_type, difficulty, description),
            "description": description,
            "needs_review": True
        })

    summary_index = next(
        (i for i, line in enumerate(lines) if CANVAS_HEADING.match(line)),
        len(lines)
    )

    if summary_index < len(lines) and CANVAS_LINK.search(text):
        # Focus on actual assignment records, not policy descriptions.
        for title, deadline, description in _canvas_rows(lines[summary_index:], academic_year):
            add_task(title, deadline, description)
    else:
        for i, line in enumerate(lines):
            if NOISE.search(line) or not classify_task(line):
                continue
            dates = extract_dates(line, academic_year)
            if dates:
                unique = {item["date"] for item in dates}
                deadline = dates[0] if len(unique) == 1 else None
                add_task(_title(line, dates), deadline, line)
                continue

            # Support a separate, explicitly labelled deadline directly
            # after a task title. Never inherit an unrelated prior date.
            if i + 1 < len(lines):
                following = lines[i + 1]
                next_dates = extract_dates(following, academic_year)
                if len(next_dates) == 1 and re.match(r"^due\b|^deadline\b", following, re.I):
                    add_task(line, next_dates[0], line + " " + following)
                    continue

            # Keep likely standalone tasks reviewable when no date exists.
            if TASK_PREFIX.search(line) and len(line) <= 200:
                add_task(line, None, line)

    topics = extract_topics(text)
    return {
        "engine": "NLP + Rule-Based" if nlp_used else "Rule-Based",
        "tasks": tasks,
        "topics": topics,
        "dates": detected_dates,
        "nlp_dates": nlp_dates,
        "summary": {
            "total_tasks": len(tasks),
            "total_topics": len(topics),
            "total_dates": len(detected_dates),
            "total_minutes": sum(task["estimated_minutes"] for task in tasks),
            "missing_deadlines": sum(task["due_date"] is None for task in tasks)
        }
    }
