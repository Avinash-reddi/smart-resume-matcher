import re

from backend.app.services.matcher import match_skills
from backend.app.services.score_calculator import calculate_skill_match_score
from backend.app.services.skill_extractor import extract_skills


def split_projects(projects_text):
    lines = projects_text.splitlines()

    projects = []
    current_project = []

    def is_project_heading(line):
        line = line.strip()

        if not line:
            return False

        if line.startswith(("•", "-", "*", "–", "▪", "â€¢")):
            return False

        if line.endswith((".", ",", ";", ":")):
            return False

        words = line.split()

        if len(words) > 12:
            return False

        lowercase_starters = {
            "as",
            "and",
            "with",
            "to",
            "for",
            "of",
            "in",
            "on",
            "by",
            "from",
            "using",
            "which",
            "that",
            "where",
            "while",
        }

        continuation = re.match(
            r"^(?:built|developed|used|created|designed|tested|analyzed|automated|implemented|"
            r"led|reduced|improved|delivered|managed|skills|tools|technologies)\b",
            line,
            re.IGNORECASE,
        )
        return words[0].lower() not in lowercase_starters and continuation is None

    for line in lines:
        line = line.strip()

        if not line:
            continue

        if is_project_heading(line):
            if current_project:
                projects.append("\n".join(current_project))

            current_project = [line]

        else:
            current_project.append(line)

    if current_project:
        projects.append("\n".join(current_project))

    return [project.strip() for project in projects if project.strip()]


def get_project_match_level(score):
    if score >= 50:
        return "Strong Match"

    if score >= 25:
        return "Partial Match"

    return "Low Match"


def match_projects(projects_text, skill_requirements):
    if not projects_text:
        return {
            "matched_projects": [],
            "project_skill_matches": {},
            "project_analysis": [],
            "project_score": 0,
            "best_matching_project": None,
            "project_suggestion": None,
        }

    projects = split_projects(projects_text)

    required_skills = set(skill_requirements["required_skills"])
    preferred_skills = set(skill_requirements["preferred_skills"])
    all_skills = required_skills | preferred_skills

    project_analysis = []
    matched_projects = []
    project_skill_matches = {}

    for project in projects:
        project_lines = project.splitlines()
        project_name = project_lines[0].strip()
        matched_skills = match_skills(extract_skills(project, all_skills), all_skills)[
            "matched_skills"
        ]
        project_score = calculate_skill_match_score(
            matched_skills, required_skills, preferred_skills, 70
        )

        project_analysis.append(
            {
                "name": project_name,
                "matched_skills": matched_skills,
                "match_score": project_score,
                "match_level": get_project_match_level(project_score),
            }
        )

        if matched_skills:
            matched_projects.append(project_name)
            project_skill_matches[project_name] = matched_skills

    project_analysis.sort(key=lambda project: project["match_score"], reverse=True)

    best_matching_project = None

    if project_analysis:
        best_project = project_analysis[0]

        if best_project["matched_skills"]:
            best_matching_project = best_project["name"]

    project_score = 0

    if project_analysis:
        project_score = project_analysis[0]["match_score"]

    project_suggestion = None

    if all_skills and project_analysis and project_score < 25:
        matched_all_project_skills = set()

        for project in project_analysis:
            matched_all_project_skills.update(project["matched_skills"])

        missing_project_skills = sorted(all_skills - matched_all_project_skills)

        project_suggestion = {
            "reason": "No existing project has a strong match with the job requirements.",
            "recommended_skills": missing_project_skills,
        }

    return {
        "matched_projects": matched_projects,
        "project_skill_matches": project_skill_matches,
        "project_analysis": project_analysis,
        "project_score": project_score,
        "best_matching_project": best_matching_project,
        "project_suggestion": project_suggestion,
    }
