import calendar
import re
from datetime import date

YEARS = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:[-–—]|to)?\s*(?:\d+(?:\.\d+)?)?\s*\+?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
ENTRY = re.compile(
    r"\b(?:freshers?|fresh graduates?|entry[- ]level|no (?:prior )?experience (?:required|needed))\b",
    re.IGNORECASE,
)
MONTHS = {month.lower(): i for i, month in enumerate(calendar.month_abbr) if month}
MONTH = r"(?:jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)"
DATE = rf"(?:{MONTH}\s+|(?:0?[1-9]|1[0-2])/)(?:19|20)\d{{2}}"
RANGE = re.compile(rf"\b({DATE})\s*(?:[-–—]|to)\s*({DATE}|present|current|now)\b", re.IGNORECASE)


def extract_experience_requirement(job_description):
    values = []
    preferred_block = False
    for line in re.split(r"[\n;]|(?<=[.!?])\s+", job_description.lower()):
        if re.match(r"\s*(?:preferred|nice[- ]to[- ]have|bonus)\b", line):
            preferred_block = True
        elif re.match(r"\s*(?:required|must[- ]have|requirements|responsibilities)\b", line):
            preferred_block = False
        if preferred_block or re.search(r"\b(?:preferred|a plus|desirable)\b", line):
            continue
        for match in YEARS.finditer(line):
            if not re.search(r"\b(?:old|ago)\b", line[match.end() : match.end() + 6]) and re.search(
                r"experience|minimum|at least|required|years?\s+(?:in|of|with)|yrs?\s+(?:in|of|with)|"
                r"^\s*[-•]?\s*\d",
                line,
            ):
                values.append(float(match[1]))
    years = max(values) if values else (0 if ENTRY.search(job_description) else None)
    return {"required_years": years, "fresher_allowed": years == 0}


def _month_index(value):
    if value.lower() in {"present", "current", "now"}:
        return date.today().year * 12 + date.today().month
    month, year = re.split(r"[/\s]+", value.lower())
    number = int(month) if month.isdigit() else MONTHS[month[:3]]
    return int(year) * 12 + number


def candidate_experience(summary, experience):
    # Count dated jobs only inside work history. Merge overlapping roles month by month.
    months = set()
    for match in RANGE.finditer(experience):
        first, last = map(_month_index, match.groups())
        now = date.today().year * 12 + date.today().month
        months.update(range(first, min(last, now) + 1))
    explicit = []
    for match in YEARS.finditer(summary + "\n" + experience):
        after = match.string[match.end() : match.end() + 70]
        if re.match(r"(?:\s+of)?\s+(?:[\w-]+\s+){0,4}experience\b", after, re.IGNORECASE):
            explicit.append(float(match[1]))
    values = explicit + ([len(months) / 12] if months else [])
    return round(max(values), 2) if values else None


def evaluate_experience_requirement(required_years, fresher_allowed, candidate_years=None):
    if required_years is None:
        status, message = "not_specified", "The posting gives no minimum years of experience."
    elif fresher_allowed:
        status, message = "eligible", "The posting accepts entry-level applicants."
    elif candidate_years is None:
        status, message = "unknown", "Check work history manually against the stated minimum."
    elif candidate_years >= required_years:
        status, message = (
            "eligible",
            "The years found in the resume meet the stated minimum. Check their relevance to this role.",
        )
    else:
        status, message = "gap", "The years identified in the resume are below the stated minimum."
    return {"status": status, "message": message, "candidate_years": candidate_years}
