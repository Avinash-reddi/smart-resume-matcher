import re

DEGREES = {
    "associate": r"associate(?:['’]s)? (?:degree|of arts|of science)",
    "bachelor": r"bachelor(?:['’]?s)?|undergraduate degree|b\.?\s?(?:tech|sc|com|eng|s|a)\.?|B\.?E\.?",
    "master": r"master(?:['’]?s)?|mba|mca|m\.?\s?(?:tech|sc|eng|s|a)\.?|M\.?E\.?",
    "phd": r"ph\.?d\.?|doctorate|doctoral degree",
}
FIELDS = (
    "computer science",
    "information technology",
    "software engineering",
    "electronics",
    "electrical engineering",
    "mechanical engineering",
    "civil engineering",
    "data science",
    "artificial intelligence",
    "statistics",
    "mathematics",
    "business administration",
    "finance",
    "accounting",
    "economics",
    "marketing",
    "design",
    "engineering",
    "nursing",
    "psychology",
    "human resources",
    "communications",
    "business",
)
FIELD_ALIASES = {
    "computer science engineering": "computer science",
    "cse": "computer science",
    "math": "mathematics",
    "maths": "mathematics",
    "it": "information technology",
}


def degree_levels(text):
    # BE, ME, MA, MS and BA are ambiguous in prose. Require uppercase for bare abbreviations.
    text = re.sub(
        r"\bMS(?=\s+(?:Excel|Office|Word|SQL|PowerPoint|Teams|Azure))",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\b(?:be|me|ma|ms|ba|as|bs)\b", "", text)
    return [
        degree
        for degree, pattern in DEGREES.items()
        if re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.IGNORECASE)
    ]


def fields_in(text):
    variants = {**{field: field for field in FIELDS}, **FIELD_ALIASES}
    pattern = (
        r"\b(?:" + "|".join(re.escape(s) for s in sorted(variants, key=len, reverse=True)) + r")\b"
    )
    text = re.sub(r"\bit\b", "", text)
    return sorted(
        {variants[match.group().lower()] for match in re.finditer(pattern, text, re.IGNORECASE)}
    )


def extract_education_requirement(job_description):
    levels, fields = [], set()
    equivalent = False
    optional = False
    for line in re.split(r"[\n;]|(?<=[.!?])\s+(?=[A-Z])", job_description):
        if re.match(r"\s*(?:preferred|nice[- ]to[- ]have|bonus)\b", line, re.IGNORECASE):
            optional = True
        if re.match(
            r"\s*(?:requirements|required|education|qualifications|must[- ]have)\b",
            line,
            re.IGNORECASE,
        ):
            optional = False
        if optional:
            continue
        # Optional qualifications on the same line should not impose a second degree.
        for part in re.split(r",\s*(?=(?:a )?(?:master|phd|bachelor))", line, flags=re.IGNORECASE):
            if re.search(
                r"\b(?:preferred|desirable|optional|no degree required)\b", part, re.IGNORECASE
            ):
                continue
            found = degree_levels(part)
            if found or re.search(r"\bdegree in\b", part, re.IGNORECASE):
                levels.extend(found)
                fields.update(fields_in(part))
                equivalent |= bool(
                    re.search(r"equivalent (?:work |practical )?experience", line, re.IGNORECASE)
                )
    degree = next((d for d in DEGREES if d in levels), None)
    return {
        "required_degree": degree,
        "required_fields": sorted(fields),
        "or_equivalent_experience": equivalent,
    }
