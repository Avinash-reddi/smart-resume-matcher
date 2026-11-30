from backend.app.services.job_parser import KNOWN_SKILLS, find_skills


def extract_skills(text: str, job_skills=(), skill_section=""):
    """Retain labeled skill lists and add evidence from the whole document."""
    categories = {}
    for line in skill_section.splitlines():
        category, separator, values = line.partition(":")
        if separator and category.strip():
            key = category.strip().lower()
            entries = [item.strip() for item in values.split(",") if item.strip()]
            categories.setdefault(key, []).extend(entries)
    extra = {part for label in job_skills for part in label.split(" or ")}.difference(KNOWN_SKILLS)
    detected = find_skills(text, extra)
    categories["detected"] = sorted(detected | set(categories.get("detected", [])))
    return categories
