import re
from datetime import datetime
from dateutil import parser


MONTHS = (
    r"January|February|March|April|May|June|"
    r"July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)

DATE_PATTERNS = [
    r"\b\d{4}-\d{1,2}-\d{1,2}\b",

    rf"\b(?:{MONTHS})\.?\s+\d{{1,2}}"
    rf"(?:st|nd|rd|th)?"
    rf"(?:,?\s+\d{{4}})?\b",

    r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b"
]


def extract_dates(text, academic_year=None):

    dates = []

    for pattern in DATE_PATTERNS:

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE
        ):

            raw_date = match.group()

            try:

                has_year = bool(
                    re.search(r"\b\d{4}\b", raw_date)
                    or re.fullmatch(
                        r"\d{1,2}/\d{1,2}/\d{2}",
                        raw_date
                    )
                )

                if not has_year and academic_year is None:

                    dates.append({
                        "original": raw_date,
                        "date": None,
                        "needs_review": True
                    })

                    continue

                default_date = datetime(
                    academic_year or datetime.now().year,
                    1,
                    1
                )

                parsed = parser.parse(
                    raw_date,
                    default=default_date,
                    fuzzy=False,
                    dayfirst=False
                )

                dates.append({
                    "original": raw_date,
                    "date": parsed.strftime("%Y-%m-%d"),
                    "needs_review": not has_year
                })

            except (ValueError, OverflowError):
                continue

    return dates