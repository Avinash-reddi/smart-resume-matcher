import re

from backend.app.services.education_parser import degree_levels, fields_in
from backend.app.services.matcher import SKILL_ALIASES, normalize_skill

KNOWN_SKILLS = (
    ".net",
    "a/b testing",
    "accessibility testing",
    "account management",
    "agile",
    "ai agents",
    "ai apis",
    "airflow",
    "algorithms",
    "angular",
    "ansible",
    "anthropic api",
    "api automation",
    "api integration",
    "api testing",
    "appium",
    "artificial intelligence",
    "asp.net",
    "auditing",
    "autocad",
    "automated testing",
    "automation",
    "aws",
    "azure",
    "bash",
    "bdd",
    "bigquery",
    "bookkeeping",
    "budgeting",
    "bug reporting",
    "business analysis",
    "business intelligence",
    "c",
    "c#",
    "c++",
    "campaign management",
    "ci/cd",
    "code review",
    "collections framework",
    "communication",
    "computer networks",
    "content marketing",
    "continuous deployment",
    "continuous integration",
    "copywriting",
    "crm",
    "css",
    "cucumber",
    "customer service",
    "cypress",
    "dashboards",
    "data analysis",
    "data analytics",
    "data cleaning",
    "data modeling",
    "data structures",
    "data validation",
    "data visualization",
    "data warehousing",
    "database",
    "database design",
    "database fundamentals",
    "dax",
    "dbms",
    "dbt",
    "deep learning",
    "defect tracking",
    "design systems",
    "django",
    "docker",
    "dom",
    "email marketing",
    "embeddings",
    "employee relations",
    "end-to-end testing",
    "etl",
    "excel",
    "exception handling",
    "exploratory testing",
    "express.js",
    "fastapi",
    "figma",
    "financial modeling",
    "financial reporting",
    "flask",
    "forecasting",
    "functional testing",
    "gcp",
    "gemini api",
    "git",
    "github",
    "github actions",
    "gitlab",
    "go",
    "google ads",
    "google analytics",
    "google sheets",
    "gradle",
    "grafana",
    "graphql",
    "hibernate",
    "html",
    "http",
    "hypothesis testing",
    "integration testing",
    "interaction design",
    "inventory management",
    "java",
    "javascript",
    "jenkins",
    "jira",
    "jmeter",
    "jpa",
    "json",
    "junit",
    "kanban",
    "kotlin",
    "kpi reporting",
    "kubernetes",
    "langchain",
    "laravel",
    "lead generation",
    "linux",
    "llms",
    "load testing",
    "looker",
    "looker studio",
    "machine learning",
    "manual testing",
    "market research",
    "matplotlib",
    "maven",
    "microservices",
    "mockito",
    "mongodb",
    "mysql",
    "natural language processing",
    "negotiation",
    "next.js",
    "node.js",
    "numpy",
    "object-oriented programming",
    "onboarding",
    "openai api",
    "operating systems",
    "oracle",
    "pandas",
    "payroll",
    "performance testing",
    "php",
    "pivot tables",
    "playwright",
    "postgresql",
    "postman",
    "power bi",
    "power query",
    "powerpoint",
    "problem solving",
    "project management",
    "prometheus",
    "prompt engineering",
    "prototyping",
    "pyspark",
    "pytest",
    "python",
    "pytorch",
    "quality assurance",
    "query optimization",
    "quickbooks",
    "r",
    "rag",
    "react",
    "reconciliation",
    "recruiting",
    "redis",
    "redshift",
    "regression testing",
    "requirements gathering",
    "responsive web design",
    "rest api",
    "risk management",
    "robot framework",
    "ruby",
    "ruby on rails",
    "rust",
    "salesforce",
    "sas",
    "scikit-learn",
    "scrum",
    "sdlc",
    "seaborn",
    "selenium",
    "sem",
    "seo",
    "snowflake",
    "software architecture",
    "software testing",
    "solidworks",
    "spark",
    "spring",
    "spring boot",
    "spring framework",
    "spring security",
    "spss",
    "sql",
    "stakeholder management",
    "statistical analysis",
    "statistics",
    "supply chain management",
    "swift",
    "system design",
    "tableau",
    "tdd",
    "tensorflow",
    "terraform",
    "test case design",
    "test execution",
    "test planning",
    "testng",
    "testrail",
    "tool use",
    "typescript",
    "uat",
    "unit testing",
    "usability testing",
    "user research",
    "vector databases",
    "visualization",
    "vlookup",
    "vue",
    "wireframing",
    "xlookup",
)


def _phrase_pattern(phrases):
    alternatives = [
        re.escape(s).replace(r"\ ", r"\s+") for s in sorted(phrases, key=lambda s: (-len(s), s))
    ]
    return re.compile(r"(?<![\w@.])(?:" + "|".join(alternatives) + r")(?![\w+#])", re.IGNORECASE)


CATALOG = _phrase_pattern(set(KNOWN_SKILLS) | set(SKILL_ALIASES))

# A heading can introduce a block, or appear after a sentence on the same line.
HEADINGS = re.compile(
    r"(?:^|(?<=[.;|])\s*|(?<=\s)(?=(?:preferred|required|must.have|nice.to.have)\b[^:.;]{0,26}:))"
    r"[\s*#•-]*(?:(?P<preferred>preferred(?: technical)?(?: skills| qualifications| requirements)?|"
    r"nice[- ]to[- ]haves?|desired skills|bonus(?: skills)?|additional skills|what would make you stand out)|"
    r"(?P<required>required(?: technical)?(?: skills| qualifications| experience)?|technical skills|skills|"
    r"must[- ]haves?|mandatory skills|(?:minimum |basic )?qualifications|(?:job )?requirements)|"
    r"(?P<neutral>responsibilities|what you.ll do|about the role)|"
    r"(?P<ignore>benefits|what we offer|about us|equal opportunity))"
    r"(?:\s*[:\-]\s*|\s*(?=$))",
    re.IGNORECASE,
)
OPTIONAL_SUFFIX = re.compile(
    r"\b(?:preferred|desirable|optional|(?:a |an )?(?:plus|bonus)|nice[- ]to[- ]have)\s*[.)!]*$",
    re.IGNORECASE,
)


def find_skills(text, extra=()):
    pattern = (
        _phrase_pattern(set(extra) | set(KNOWN_SKILLS) | set(SKILL_ALIASES)) if extra else CATALOG
    )
    found = set()
    for match in pattern.finditer(text):
        term = match.group()
        # Common English words only denote these languages in technical contexts.
        if term.lower() == "go" and re.match(
            r"[ -](?:to|live|ahead|above|the|beyond|getter|market)\b",
            text[match.end() :],
            re.IGNORECASE,
        ):
            continue
        if term.lower() == "excel" and re.match(
            r"\s+(?:at|in (?:this|your|the) role)\b", text[match.end() :], re.IGNORECASE
        ):
            continue
        if re.search(
            r"\b(?:no (?:prior )?(?:experience|exposure)(?: with| in)?|never used|unfamiliar with)\s+$",
            text[max(0, match.start() - 45) : match.start()],
            re.IGNORECASE,
        ):
            continue
        if re.match(
            r"\s+(?:(?:is|experience is) )?not (?:required|necessary)\b",
            text[match.end() :],
            re.IGNORECASE,
        ):
            continue
        found.add(normalize_skill(term))
    return found


def _alternatives(clause, terms):
    """Group consecutive named alternatives, e.g. Selenium or Cypress."""
    if not terms or not re.search(r"\bor\b", clause, re.IGNORECASE):
        return terms
    pattern = _phrase_pattern(terms | set(SKILL_ALIASES))
    matches = list(pattern.finditer(clause))
    result = terms.copy()
    group = []
    for i, match in enumerate(matches):
        name = normalize_skill(match.group())
        if name not in terms:
            continue
        group.append(name)
        if i + 1 < len(matches) and re.fullmatch(
            r"\s+or\s+", clause[match.end() : matches[i + 1].start()], re.IGNORECASE
        ):
            continue
        if len(set(group)) > 1:
            result.difference_update(group)
            result.add(" or ".join(sorted(set(group))))
        group.clear()
    return result


def _listed_skills(text):
    """Keep concise named items in explicit lists, including unfamiliar tools."""
    result = set()
    for item in re.split(r"[,;|•]|\s+(?:and|or)\s+", text, flags=re.IGNORECASE):
        item = item.strip(" \t*-:.()")
        if (
            len(item) <= 48
            and 0 < len(item.split()) <= 4
            and re.fullmatch(r"[\w+#./& -]+", item)
            and not CATALOG.search(item)
            and not re.search(
                r"\b(?:a|an|the|in|of|with|using|for|to|you|we|is|are|must|"
                r"years?|experience|degree|bachelor|master|preferred|required|skills?|"
                r"strong|excellent|proficiency|familiarity|knowledge|ability)\b",
                item,
                re.IGNORECASE,
            )
        ):
            result.add(normalize_skill(item))
    return result


def extract_required_and_preferred_skills(job_description: str):
    groups = {"required": set(), "preferred": set()}
    mode, explicit_list = "required", False

    def collect(chunk):
        if mode == "ignore":
            return
        for clause in re.split(
            r";|(?<=\.)\s+|(?<=required)(?:,| and)\s*|(?<=preferred)(?:,| and)\s*|"
            r",\s*(?=(?:but |while ))|\s+(?:but|while)\s+",
            chunk,
            flags=re.IGNORECASE,
        ):
            optional = OPTIONAL_SUFFIX.search(clause)
            target = "preferred" if optional else mode
            terms = find_skills(clause)
            if degree_levels(clause) or re.search(r"\bdegree in\b", clause, re.IGNORECASE):
                terms.difference_update(fields_in(clause))
            elif explicit_list:
                terms.update(_listed_skills(clause[: optional.start()] if optional else clause))
            groups[target].update(_alternatives(clause, terms))

    lines = [line.strip() for line in job_description.splitlines() if line.strip()]
    # A standalone job title provides semantic context. Duties and qualifications
    # below it supply the scored requirements ("QA Automation" is not two gaps).
    if len(lines) > 1:
        title = re.sub(r"^(?:job title|role)\s*:\s*", "", lines[0], flags=re.IGNORECASE)
        title_words = title.split()
        requirement_cue = re.search(
            r"\b(?:required?|must|preferred|knowledge|proficien\w*|experience|skills?|"
            r"using|with|and|or|should|ability|years?)\b",
            title,
            re.IGNORECASE,
        )
        # Keep single tool names in line-by-line requirement lists.
        standalone_tool = CATALOG.fullmatch(title) and (
            len(title_words) == 1 or HEADINGS.match(lines[1])
        )
        if (
            not standalone_tool
            and 1 <= len(title_words) <= 8
            and not requirement_cue
            and re.fullmatch(r"[\w &/()+#.-]+", title)
            and not title.endswith(".")
            and (len(lines[1].split()) >= 3 or HEADINGS.match(lines[1]))
        ):
            lines = lines[1:]

    for line in lines:
        pos = 0
        for heading in HEADINGS.finditer(line):
            collect(line[pos : heading.start()])
            mode = heading.lastgroup
            explicit_list = mode in groups
            if mode == "neutral":
                mode = "required"
            pos = heading.end()
        collect(line[pos:])

    required = groups["required"]
    preferred = groups["preferred"] - required
    return {
        "required_skills": sorted(required),
        "preferred_skills": sorted(preferred),
        "all_skills": sorted(required | preferred),
    }


def extract_jd_skills(job_description: str):
    return extract_required_and_preferred_skills(job_description)["all_skills"]
