from backend.app.services.education_parser import DEGREES, degree_levels, fields_in


def evaluate_education_match(resume_education, education_requirement):
    degree = education_requirement["required_degree"]
    fields = set(education_requirement["required_fields"])
    if not degree and not fields:
        return {"status": "not_specified", "message": "No required degree or field was identified."}
    ranks = list(DEGREES)
    levels = degree_levels(resume_education)
    degree_match = not degree or any(ranks.index(level) >= ranks.index(degree) for level in levels)
    found_fields = fields_in(resume_education)
    matches = sorted(fields.intersection(found_fields))
    if (
        "engineering" in fields
        and any("engineering" in item for item in found_fields)
        and "engineering" not in matches
    ):
        matches.append("engineering")
    if not resume_education.strip():
        status, message = (
            "unknown",
            "No education section was identified. Check the resume manually.",
        )
    elif degree_match and (not fields or matches):
        status, message = "matched", "The education section meets the identified requirement."
    elif education_requirement.get("or_equivalent_experience"):
        status, message = (
            "unknown",
            "The posting accepts equivalent experience. Review that evidence manually.",
        )
    else:
        status, message = (
            "gap",
            "The requested degree level or field was not found in the education section.",
        )
    return {
        "status": status,
        "message": message,
        "degree_match": degree_match,
        "field_matches": matches,
    }
