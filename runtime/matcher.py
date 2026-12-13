import re, json
from types import SimpleNamespace as AdviceContext
from backend.app.services.education_matcher import evaluate_education_match
from backend.app.services.education_parser import extract_education_requirement
from backend.app.services.experience_parser import (
    candidate_experience,
    evaluate_experience_requirement,
    extract_experience_requirement,
)
from backend.app.services.job_parser import extract_required_and_preferred_skills
from backend.app.services.matcher import match_skills
from backend.app.services.project_matcher import match_projects
from backend.app.services.resume_improvement import analyze_resume_improvements

from backend.app.services.score_calculator import calculate_skill_match_score, score_breakdown
from backend.app.services.section_parser import parse_sections

from backend.app.services.skill_extractor import extract_skills

def skill_result(resume_skills, requirements):
    result = match_skills(resume_skills, requirements["all_skills"])
    score = calculate_skill_match_score(
        result["matched_skills"], requirements["required_skills"], requirements["preferred_skills"]
    )
    return result, score


def analyze_resume(text,job_description,similarity,method):
    reqs = extract_required_and_preferred_skills(job_description)
    sections = parse_sections(text)
    resume_skills = extract_skills(text, reqs["all_skills"], sections["skills"])
    result, score = skill_result(resume_skills, reqs)
    projects = match_projects(sections["projects"], reqs)
    experience = extract_experience_requirement(job_description)
    years = candidate_experience(sections["summary"] or sections["other"], sections["experience"])
    experience_status = evaluate_experience_requirement(**experience, candidate_years=years)
    education = extract_education_requirement(job_description)
    education_match = evaluate_education_match(sections["education"], education)
    improvements = analyze_resume_improvements(sections, reqs, projects, result["matched_skills"])

    # A missing portfolio only counts as a gap if the posting asks for it.
    wants_projects = re.search(
        r"\b(?:portfolio|(?:personal|academic|sample|relevant) projects?)\b",
        job_description,
        re.IGNORECASE,
    )
    project_applicable = bool(
        reqs["all_skills"] and (projects["project_analysis"] or wants_projects)
    )
    projects["scored"] = project_applicable
    final, breakdown = score_breakdown(
        score if reqs["all_skills"] else None,
        similarity,
        projects["project_score"] if project_applicable else None,
        method,
    )
    context = advice_context(job_description, result, reqs, projects, improvements)
    return {

        "resume_skills": resume_skills,
        "jd_skills": reqs["all_skills"],
        "skill_requirements": reqs,
        **result,
        "skill_match_score": score,
        "semantic_score": similarity,
        "similarity_method": method,
        "score_breakdown": breakdown,
        "final_match_score": final,
        "experience_requirement": experience,
        "experience_status": experience_status,
        "education_requirement": education,
        "education_match": education_match,
        "project_match": projects,
        "resume_improvement_analysis": improvements,
        "ai_recommendations": format_advice(context),
        "recommendation_source": "rules",

    }


def advice_context(job, match, requirements, projects, improvements):
    missing = set(match["missing_skills"])
    first_line = next(line.strip() for line in job.splitlines() if line.strip())
    checks = improvements["improvements"]
    tip = next(
        (item["suggestion"] for item in checks if item["status"] != "good"), checks[0]["suggestion"]
    )
    return AdviceContext(
        role=first_line[:160],
        matched=match["matched_skills"][:6],
        missing_required=sorted(missing.intersection(requirements["required_skills"]))[:6],
        missing_preferred=sorted(missing.intersection(requirements["preferred_skills"]))[:4],
        best_project=(projects["best_matching_project"] or "")[:150] or None,
        improvement=tip,
    )


def format_advice(context, model=None):
    gaps = context.missing_required + context.missing_preferred
    priorities = gaps[:5]
    focus = ", ".join((gaps or context.matched)[:2])
    if context.best_project:
        project = f"Expand {context.best_project} with one example of your contribution and how you measured the result."
    elif focus:
        project = f"Build a small example using {focus}. Describe the problem, your approach and what you measured."
    else:
        project = (
            "Choose one responsibility in the posting and show a work sample that demonstrates it."
        )
    gap_items = [f"{s} (required)" for s in context.missing_required] + [
        f"{s} (preferred)" for s in context.missing_preferred
    ]
    if not gap_items:
        gap_items = [
            "All identified job skills appear in the resume."
            if context.matched
            else "No specific skills were identified. Compare the job duties with your work samples."
        ]
    sections = [
        ("Skill Gaps", gap_items),
        ("Project Recommendations", [model.project if model else project]),
        ("Resume Improvements", [model.improvement if model else context.improvement]),
        (
            "Learning Priorities",
            priorities or ["Deepen the skills used in your strongest relevant example."],
        ),
    ]
    return "\n\n".join(
        f"{i}. **{heading}**\n" + "\n".join(f"- {line}" for line in lines)
        for i, (heading, lines) in enumerate(sections, 1)
    )


from collections import Counter
def _word_similarity(left, right):
    stop = {
        "a",
        "an",
        "the",
        "in",
        "and",
        "or",
        "to",
        "with",
        "of",
        "at",
        "for",
        "we",
        "are",
        "you",
        "is",
        "as",
        "be",
        "our",
        "will",
        "on",
        "by",
    }

    def counts(text):
        return Counter(word for word in re.findall(r"[\w+#]+", text.lower()) if word not in stop)

    a, b = counts(left), counts(right)
    dot = sum(count * b[word] for word, count in a.items())
    norm = (sum(n * n for n in a.values()) * sum(n * n for n in b.values())) ** 0.5
    return dot / norm if norm else 0.0


def evaluate(text, job, score):
    method = "Semantic Similarity"
    if score < 0:
        score = round(100 * _word_similarity(text, job), 2)
        method = "Text Similarity"
    return json.dumps(analyze_resume(text, job, score, method))
