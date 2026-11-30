import re

SKILL_ALIASES = {
    "a/b tests": "a/b testing",
    "ab testing": "a/b testing",
    "advanced excel": "excel",
    "ai agent": "ai agents",
    "amazon web services": "aws",
    "anthropic": "anthropic api",
    "api tests": "api testing",
    "automated tests": "automated testing",
    "automating tests": "automated testing",
    "automation testing": "automated testing",
    "aws services": "aws",
    "bug tracking": "defect tracking",
    "code reviews": "code review",
    "continuous integration/continuous delivery": "ci/cd",
    "core java": "java",
    "css3": "css",
    "customer relationship management": "crm",
    "dashboard": "dashboards",
    "data cleansing": "data cleaning",
    "data modelling": "data modeling",
    "data visualisation": "data visualization",
    "e2e testing": "end-to-end testing",
    "embedding": "embeddings",
    "end to end testing": "end-to-end testing",
    "express": "express.js",
    "figma design": "figma",
    "gemini": "gemini api",
    "git hub": "github",
    "golang": "go",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "html5": "html",
    "java 8": "java",
    "java 8+": "java",
    "javascript (es6+)": "javascript",
    "javascript es6+": "javascript",
    "k8s": "kubernetes",
    "large language models": "llms",
    "llm": "llms",
    "microservices architecture": "microservices",
    "microsoft excel": "excel",
    "ms azure": "azure",
    "ms excel": "excel",
    "nlp": "natural language processing",
    "node": "node.js",
    "nodejs": "node.js",
    "object oriented programming": "object-oriented programming",
    "oop": "object-oriented programming",
    "oop principles": "object-oriented programming",
    "oops": "object-oriented programming",
    "openai": "openai api",
    "pivot table": "pivot tables",
    "postgres": "postgresql",
    "power-bi": "power bi",
    "powerbi": "power bi",
    "qa": "quality assurance",
    "quality-assurance": "quality assurance",
    "r programming": "r",
    "react.js": "react",
    "reactjs": "react",
    "regression tests": "regression testing",
    "rest api design": "rest api",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful api design": "rest api",
    "restful apis": "rest api",
    "retrieval augmented generation": "rag",
    "retrieval-augmented generation": "rag",
    "scikit learn": "scikit-learn",
    "search engine optimization": "seo",
    "spring frameworks": "spring framework",
    "statistical analyses": "statistical analysis",
    "test automation": "automated testing",
    "test case": "test case design",
    "test case creation": "test case design",
    "test case writing": "test case design",
    "test cases": "test case design",
    "test plans": "test planning",
    "tool calling": "tool use",
    "tool usage": "tool use",
    "user acceptance testing": "uat",
    "user acceptance tests": "uat",
    "vector database": "vector databases",
    "visualisation": "visualization",
    "ms office": "microsoft office",
    "power bi desktop": "power bi",
    "continuous integration and continuous delivery": "ci/cd",
    "test cases design": "test case design",
}


def normalize_skill(skill):
    skill = skill.lower().strip()

    # Remove proficiency labels.
    skill = re.sub(r"\s*\((basics|basic|beginner|intermediate|advanced)\)\s*", "", skill)

    skill = re.sub(r"\s+", " ", skill)

    skill = SKILL_ALIASES.get(skill, skill)

    return skill


def match_skills(resume_skills, jd_skills):
    evidence = {normalize_skill(skill) for skills in resume_skills.values() for skill in skills}
    requirements = {normalize_skill(skill) for skill in jd_skills}
    matched = {skill for skill in requirements if evidence.intersection(skill.split(" or "))}
    return {"matched_skills": sorted(matched), "missing_skills": sorted(requirements - matched)}
