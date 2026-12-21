import re
from datetime import date


MONTHS = (
    r"January|February|March|April|May|June|"
    r"July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec"
)

MONTH_NUMBERS = {
    name: number
    for number, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun",
         "jul", "aug", "sep", "oct", "nov", "dec"),
        start=1
    )
}

# ISO, American numeric, month-first, and day-first written dates.
# Match in document order and avoid partial matches of invalid dates.
DATE_PATTERNS = [
    r"(?P<iso>\d{4}-\d{1,2}-\d{1,2})",
    r"(?P<numeric>\d{1,2}/\d{1,2}(?:/(?:\d{4}|\d{2}))?)",
    rf"(?P<month_first>(?:{MONTHS})\.?[ \t]+\d{{1,2}}"
    rf"(?:st|nd|rd|th)?(?:,?[ \t]+(?:\d{{4}}|\d{{2}})(?![\d:]))?)",
    rf"(?P<day_first>\d{{1,2}}(?:st|nd|rd|th)?[ \t]+"
    rf"(?:{MONTHS})\.?(?:,?[ \t]+(?:\d{{4}}|\d{{2}})(?![\d:]))?)"
]

DATE_REGEX = re.compile(
    r"(?<![\w/\-])(?:" + "|".join(DATE_PATTERNS) + r")(?![\w/\-])",
    re.IGNORECASE
)


def normalize_year(value, academic_year=None):
    if value is None:
        return academic_year

    year = int(value)

    # Interpret two-digit years in the 2000s when no academic year
    # is supplied. Otherwise choose the closest matching century.
    if len(value) == 2:
        if academic_year is None:
            return 2000 + year

        century = (academic_year // 100) * 100
        candidates = [
            century - 100 + year,
            century + year,
            century + 100 + year
        ]

        return min(
            candidates,
            key=lambda candidate: (
                abs(candidate - academic_year),
                -candidate
            )
        )

    return year


def extract_dates(text, academic_year=None):
    if not text:
        return []

    if academic_year is not None:
        academic_year = int(academic_year)

        if not 1900 <= academic_year <= 2100:
            raise ValueError("Invalid academic year.")

    dates = []

    for match in DATE_REGEX.finditer(text):
        raw_date = match.group()
        kind = match.lastgroup

        try:
            if kind == "iso":
                raw_year, month, day = raw_date.split("-")

            elif kind == "numeric":
                parts = raw_date.split("/")
                month, day = parts[:2]
                raw_year = parts[2] if len(parts) == 3 else None

            else:
                # Strip ordinal suffixes and separate the month,
                # day, and optional year.
                cleaned = re.sub(
                    r"(?<=\d)(?:st|nd|rd|th)\b",
                    "",
                    raw_date,
                    flags=re.IGNORECASE
                )

                parts = re.findall(r"[A-Za-z]+|\d+", cleaned)

                if kind == "month_first":
                    month_name, day = parts[:2]
                else:
                    day, month_name = parts[:2]

                month = MONTH_NUMBERS[month_name.lower()[:3]]
                raw_year = parts[2] if len(parts) == 3 else None

            year = normalize_year(raw_year, academic_year)

            # Validate even when a year has not been provided.
            # A leap year allows February 29 to remain reviewable.
            parsed = date(
                year if year is not None else 2000,
                int(month),
                int(day)
            )

            dates.append({
                "original": raw_date,
                "date": parsed.isoformat() if year is not None else None,
                "needs_review": raw_year is None
            })

        except (ValueError, OverflowError, KeyError):
            # Invalid calendar dates are not accepted.
            continue

    return dates
