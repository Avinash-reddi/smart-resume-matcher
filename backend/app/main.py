import os
import re
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.services.ai_recommender import (
    AdviceContext,
    advice_context,
    format_advice,
    generate_recommendations,
)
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
from backend.app.services.resume_parser import read_resume
from backend.app.services.score_calculator import calculate_skill_match_score, score_breakdown
from backend.app.services.section_parser import parse_sections
from backend.app.services.semantic_matcher import compare_documents
from backend.app.services.skill_extractor import extract_skills

app = FastAPI(title="Smart Resume Job Matching Engine", version="1.1.0")
frontend_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
public_origin = os.environ.get("FRONTEND_ORIGIN", "").strip().rstrip("/")
if public_origin:
    frontend_origins.append(public_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class JobDescriptionRequest(BaseModel):
    job_description: str = Field(max_length=50000)


def job_requirements(job):
    if not job.strip():
        raise HTTPException(422, "Please enter a job description.")
    if len(job) > 50000:
        raise HTTPException(413, "Please limit the job description to 50,000 characters.")
    return extract_required_and_preferred_skills(job)


def skill_result(resume_skills, requirements):
    result = match_skills(resume_skills, requirements["all_skills"])
    score = calculate_skill_match_score(
        result["matched_skills"], requirements["required_skills"], requirements["preferred_skills"]
    )
    return result, score


@app.get("/")
def home():
    return {"message": "Smart Resume Job Matching Engine is running!"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/job/description")
def extract_job_skills(request: JobDescriptionRequest):
    return {"skills": job_requirements(request.job_description)["all_skills"]}


@app.post("/match")
def match_resume_to_job(resume_skills: dict[str, list[str]], job_description: str):
    reqs = job_requirements(job_description)
    result, score = skill_result(resume_skills, reqs)
    return {"jd_skills": reqs["all_skills"], **result, "match_score": score}


@app.post("/resume/upload")
def upload_resume(file: Annotated[UploadFile, File()]):
    text = read_resume(file)
    sections = parse_sections(text)
    return {
        "filename": file.filename,
        "message": "Resume uploaded successfully",
        "text": text,
        "sections": sections,
        "skills": extract_skills(text, skill_section=sections["skills"]),
    }


@app.post("/analyze")
def analyze_resume(file: Annotated[UploadFile, File()], job_description: Annotated[str, Form()]):
    reqs = job_requirements(job_description)
    text = read_resume(file)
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
    similarity, method = compare_documents(text, job_description)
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
        "filename": file.filename,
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
        "recommendation_context": context,
    }


@app.post("/recommendations")
async def recommendations(context: AdviceContext):
    return await generate_recommendations(context)
