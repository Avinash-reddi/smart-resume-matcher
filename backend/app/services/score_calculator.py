def calculate_skill_match_score(
    matched_skills, required_skills, preferred_skills, required_weight=80
):
    required = set(required_skills)
    preferred = set(preferred_skills) - required
    matched = set(matched_skills)
    groups = ((required, required_weight), (preferred, 100 - required_weight))
    available = sum(weight for skills, weight in groups if skills)
    if not available:
        return 0
    points = sum(
        weight * len(matched & skills) / len(skills) for skills, weight in groups if skills
    )
    return round(100 * points / available, 2)


def score_breakdown(skill_score, similarity, project_score, similarity_label):
    components = [
        ("Skill Matching", skill_score, 60),
        (similarity_label, similarity, 20),
        ("Project Relevance", project_score, 20),
    ]
    available = sum(weight for _, score, weight in components if score is not None)
    rows = []
    for name, score, base_weight in components:
        weight = 100 * base_weight / available if score is not None else 0
        rows.append(
            {
                "name": name,
                "score": score,
                "weight": round(weight, 2),
                "contribution": round((score or 0) * weight / 100, 2),
            }
        )
    return round(sum(row["contribution"] for row in rows), 2), rows
