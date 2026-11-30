"""Run from the project root: python -m unittest discover -s backend/tests -v."""

import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import httpx
import pymupdf
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.education_parser import extract_education_requirement
from backend.app.services.experience_parser import candidate_experience
from backend.app.services.job_parser import extract_required_and_preferred_skills
from backend.app.services.score_calculator import calculate_skill_match_score
from backend.app.services.semantic_matcher import compare_documents

# The postings and candidate evidence are written independently. Each candidate lacks
# a named preferred skill, so that even the on-role examples have useful feedback.
CASES = [
    (
        "QA automation",
        "Test checkout and registration flows. Require Selenium, API testing and regression testing.\nNice to have: Jenkins.",
        "Quality engineer",
        "Maintained Selenium browser suites and used Postman for API testing. Ran regression tests before releases.",
        "Checkout validation",
        "Automated Selenium regression testing for guest orders.",
        "jenkins",
    ),
    (
        "Manual QA",
        "Run exploratory testing and manual testing for a mobile team. Track issues in Jira.\nPreferred qualifications: TestRail.",
        "Software tester",
        "Performed exploratory testing of Android releases. Used manual testing to reproduce payment issues in Jira.",
        "Mobile release checklist",
        "Designed manual testing sessions and recorded defects in Jira.",
        "testrail",
    ),
    (
        "Data analytics",
        "Investigate customer churn with SQL and Excel. Publish a Power BI report.\nPreferred skills: Tableau.",
        "Reporting analyst",
        "Queried orders with SQL. Built pivot tables in Microsoft Excel and reported cohort trends using PowerBI.",
        "Retention workbook",
        "Used Power BI and SQL to compare first-month retention by region.",
        "tableau",
    ),
    (
        "Data engineering",
        "Operate ETL pipelines in Airflow and Snowflake.\nBonus skills: dbt.",
        "Warehouse engineer",
        "Scheduled nightly ETL with Airflow. Loaded Snowflake tables and checked row counts.",
        "Billing ingestion",
        "Built an Airflow DAG with ETL quality checks for Snowflake.",
        "dbt",
    ),
    (
        "Data science",
        "Model demand with Python, scikit-learn and hypothesis testing.\nPreferred skills: PyTorch.",
        "Statistical modeller",
        "Forecast weekly demand with Python. Evaluated scikit-learn estimators and performed hypothesis testing.",
        "Demand forecasting",
        "Used scikit learn with Python and measured prediction errors on held-out stores.",
        "pytorch",
    ),
    (
        "Generative AI",
        "Build RAG search with vector databases and FastAPI.\nPreferred: Anthropic API.",
        "Applied ML developer",
        "Built retrieval-augmented generation for help articles. Indexed snippets in a vector database and served answers via FastAPI.",
        "Document assistant",
        "Built a RAG service in FastAPI backed by a vector database.",
        "anthropic api",
    ),
    (
        "Java backend",
        "Maintain payment APIs in Java with Spring Boot and PostgreSQL.\nPreferred: Kubernetes.",
        "Payments developer",
        "Implemented Java services using Spring Boot. Reviewed Postgres migrations and traced slow queries.",
        "Ledger service",
        "Used core Java, Spring Boot and PostgreSQL to reconcile duplicate entries.",
        "kubernetes",
    ),
    (
        "Frontend",
        "Deliver accessible interfaces with React, TypeScript and CSS.\nNice to have: Cypress.",
        "UI engineer",
        "Shipped TypeScript components in ReactJS. Maintained responsive CSS3 styles across desktop and mobile layouts.",
        "Appointment scheduler",
        "Developed a React.js calendar in TypeScript with keyboard navigation.",
        "cypress",
    ),
    (
        "DevOps",
        "Provision AWS infrastructure with Terraform and Docker.\nPreferred: Grafana.",
        "Infrastructure engineer",
        "Maintained Terraform modules for Amazon Web Services. Built Docker images and reviewed deployment plans.",
        "Environment provisioning",
        "Created AWS sandbox accounts through Terraform and shipped tools in Docker.",
        "grafana",
    ),
    (
        "Product design",
        "Plan user research, prototyping and usability testing in Figma.\nBonus: Design systems.",
        "Interaction designer",
        "Conducted user research and usability testing. Led prototyping in Figma for a mobile account-opening flow.",
        "Onboarding redesign",
        "Ran usability testing on Figma prototypes and revised navigation.",
        "design systems",
    ),
    (
        "Financial accounting",
        "Own reconciliation, financial reporting and QuickBooks.\nPreferred skills: Payroll.",
        "General ledger associate",
        "Prepared financial reporting packs and monthly reconciliation schedules. Maintained QuickBooks for a retailer.",
        "Month-end close",
        "Used QuickBooks for reconciliation and reviewed exceptions with the controller.",
        "payroll",
    ),
    (
        "Digital marketing",
        "Grow organic traffic with SEO, Google Analytics and copywriting.\nPreferred: Google Ads.",
        "Content strategist",
        "Delivered copywriting and search engine optimization for product pages. Used Google Analytics to measure visits.",
        "Organic acquisition",
        "Measured SEO landing page conversion with Google Analytics.",
        "google ads",
    ),
    (
        "Mechanical design",
        "Prepare manufacturing drawings using SolidWorks and AutoCAD.\nNice to have: ANSYS.",
        "CAD technician",
        "Developed enclosure drawings in SolidWorks. Corrected AutoCAD tolerances with the production team.",
        "Fixture redesign",
        "Used SolidWorks and AutoCAD to check assembly clearances.",
        "ansys",
    ),
    (
        "Human resources",
        "Coordinate recruiting, onboarding and employee relations.\nPreferred: Workday.",
        "People operations coordinator",
        "Led recruiting for branch staff and onboarding for new hires. Supported employee relations cases.",
        "Branch hiring programme",
        "Tracked recruiting milestones and onboarding completion.",
        "workday",
    ),
    (
        "Clinical nursing",
        "Required skills: patient assessment, wound care, medication administration.\nPreferred qualifications: Epic.",
        "Registered nurse",
        "Documented patient assessment on a surgical ward. Managed wound care and medication administration rounds.",
        "Ward handover review",
        "Reviewed wound care documentation and patient assessment handovers.",
        "epic",
    ),
]


def pdf(text):
    with pymupdf.open() as doc:
        page = doc.new_page()
        assert page.insert_textbox((48, 45, 545, 790), text, fontsize=11) >= 0
        return doc.tobytes()


def documents():
    return [
        (
            name,
            name + "\n" + job,
            pdf(
                f"Sample Candidate\nProfile: {title}\nWork History\n{work}\nProjects\n{project}\n- {detail}\nEducation\nBachelor of Science"
            ),
            gap,
        )
        for name, job, title, work, project, detail, gap in CASES
    ]


def analyze(client, resume, job):
    result = client.post(
        "/analyze",
        files={"file": ("resume.pdf", resume, "application/pdf")},
        data={"job_description": job},
    )
    assert result.status_code == 200, result.text
    return result.json()


class RoleMatrix(unittest.TestCase):
    def test_all_resume_job_pairs(self):
        docs = documents()
        with TestClient(app) as client:
            for job_index, (role, job, _, gap) in enumerate(docs):
                with self.subTest(role=role):
                    scores = []
                    for index, (_, _, resume, _) in enumerate(docs):
                        result = analyze(client, resume, job)
                        score = result["final_match_score"]
                        self.assertAlmostEqual(
                            score,
                            sum(c["contribution"] for c in result["score_breakdown"]),
                            places=2,
                        )
                        self.assertTrue(0 <= score <= 100)
                        scores.append(score)
                        if index == job_index:
                            self.assertIn(gap, result["skill_requirements"]["preferred_skills"])
                            self.assertIn(gap, result["missing_skills"])
                            self.assertGreaterEqual(len(result["matched_skills"]), 2)
                            self.assertIn(gap, result["ai_recommendations"])
                            self.assertEqual(
                                result["resume_improvement_analysis"]["total_checks"], 5
                            )
                    self.assertGreater(
                        scores[job_index], max(scores[:job_index] + scores[job_index + 1 :]), scores
                    )


class Regressions(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_skill_weights(self):
        self.assertEqual(calculate_skill_match_score(["sql"], ["sql"], []), 100)
        self.assertEqual(calculate_skill_match_score(["sql"], [], ["sql"]), 100)
        self.assertEqual(calculate_skill_match_score(["sql"], ["sql"], ["excel"]), 80)
        self.assertEqual(calculate_skill_match_score([], [], []), 0)

    def test_heading_switches_and_aliases(self):
        result = extract_required_and_preferred_skills(
            "Preferred qualifications: PowerBI, Figma. Required skills: SQL, Figma.\nBonus: ReactJS.\nBenefits: excel at work."
        )
        self.assertEqual(result["required_skills"], ["figma", "sql"])
        self.assertEqual(result["preferred_skills"], ["power bi", "react"])
        self.assertEqual(
            extract_required_and_preferred_skills("C++, C# and JavaScript")["all_skills"],
            ["c#", "c++", "javascript"],
        )

    def test_inline_requirements(self):
        result = extract_required_and_preferred_skills("SQL is required, Tableau is preferred.")
        self.assertEqual(result["required_skills"], ["sql"])
        self.assertEqual(result["preferred_skills"], ["tableau"])

    def test_alternatives_and_negated_evidence(self):
        data = analyze(
            self.client,
            pdf("Projects\nRelease suite\n- Used Cypress. No experience with Jira."),
            "Required skills: Selenium or Cypress, Jira.",
        )
        self.assertEqual(data["matched_skills"], ["cypress or selenium"])
        self.assertEqual(data["missing_skills"], ["jira"])
        self.assertEqual(data["skill_match_score"], 50)
        self.assertEqual(data["project_match"]["project_score"], 50)

    def test_degree_fields_and_common_words_are_not_extra_skills(self):
        result = extract_required_and_preferred_skills(
            "Must have: SQL. Bachelor's degree in Statistics. You excel at your work."
        )
        self.assertEqual(result["all_skills"], ["sql"])
        self.assertIsNone(
            extract_education_requirement("Proficient in MS Excel.")["required_degree"]
        )

    def test_school_and_experience(self):
        resume = pdf(
            "Summary: QA engineer\nExperience\nQA lead Jan 2020 - Dec 2022\nSelenium testing\nEducation\nM.Sc. in Statistics"
        )
        job = "Required: Selenium. 2-4 years of experience. Bachelor's degree in Mathematics, Statistics, or Economics."
        result = analyze(self.client, resume, job)
        self.assertEqual(result["experience_status"]["status"], "eligible")
        self.assertEqual(result["education_match"]["status"], "matched")
        self.assertEqual(candidate_experience("", "Jan 2020 - Dec 2021\nJul 2021 - Dec 2022"), 3)
        self.assertIsNone(
            extract_education_requirement("You will be responsible for reporting.")[
                "required_degree"
            ]
        )
        self.assertEqual(result["score_breakdown"][-1]["score"], None)

    def test_unrecognised_role(self):
        result = analyze(
            self.client,
            pdf("I graft heritage apple trees."),
            "Graft heritage apples in a hillside orchard.",
        )
        self.assertEqual(result["experience_status"]["status"], "not_specified")
        self.assertEqual(result["score_breakdown"][1]["weight"], 100)
        self.assertIn("No specific skills", result["ai_recommendations"])

    def test_no_years_evidence(self):
        result = analyze(self.client, pdf("Skills: Jira"), "Manual testing. 3 years of experience.")
        self.assertEqual(result["experience_status"]["status"], "unknown")

    def test_legacy_routes(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "healthy"})
        job = "SQL\nPreferred: ReactJS"
        result = self.client.post("/job/description", json={"job_description": job}).json()
        self.assertEqual(result["skills"], ["react", "sql"])
        resume = self.client.post(
            "/resume/upload", files={"file": ("resume.pdf", pdf("Skills\nLanguages: SQL"))}
        ).json()
        self.assertIn("sql", resume["skills"]["detected"])
        self.assertEqual(resume["skills"]["languages"], ["SQL"])
        matched = self.client.post(
            "/match", params={"job_description": job}, json=resume["skills"]
        ).json()
        self.assertEqual(matched["match_score"], 80)
        self.assertEqual(matched["missing_skills"], ["react"])

    def test_portfolio_and_partial_matches(self):
        resume = pdf("Experience\nPrepared weekly Excel reports.")
        posting = "Required skills: Excel, SQL."
        data = analyze(self.client, resume, posting)
        self.assertEqual(data["skill_match_score"], 50)
        self.assertEqual(data["score_breakdown"][0]["weight"], 75)
        data = analyze(self.client, resume, posting + " Please submit a portfolio.")
        self.assertEqual(data["score_breakdown"][-1]["weight"], 20)
        self.assertEqual(data["score_breakdown"][-1]["score"], 0)

    def test_encrypted_and_blank_input(self):
        with pymupdf.open(stream=pdf("Skills: Excel")) as doc:
            protected = doc.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="example", user_pw="test"
            )
        for file, job in [(protected, "Excel"), (pdf("Skills: Excel"), "   ")]:
            response = self.client.post(
                "/analyze", files={"file": ("resume.pdf", file)}, data={"job_description": job}
            )
            self.assertEqual(response.status_code, 422)

    def test_incomplete_ai_response(self):
        context = analyze(self.client, pdf("Skills: Excel"), "Required: SQL")[
            "recommendation_context"
        ]
        for body in (
            {"done": False},
            {"done": True, "response": "invalid"},
            {"done": True, "response": "{}"},
        ):
            reply = httpx.Response(
                200, json=body, request=httpx.Request("POST", "http://localhost")
            )
            with patch("httpx.AsyncClient.post", return_value=reply):
                self.assertEqual(
                    self.client.post("/recommendations", json=context).json()["source"], "rules"
                )

    def test_bad_uploads(self):
        for filename, body, status in [
            ("file.txt", b"abc", 400),
            ("resume.pdf", b"", 422),
            ("resume.pdf", b"invalid", 422),
            ("resume.pdf", pdf(" "), 422),
        ]:
            with self.subTest(filename=filename, body_length=len(body)):
                r = self.client.post(
                    "/analyze", files={"file": (filename, body)}, data={"job_description": "SQL"}
                )
                self.assertEqual(r.status_code, status)

    def test_same_filename_concurrently(self):
        job = "Required skills: Selenium, Excel"
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda skill: analyze(self.client, pdf(f"Skills: {skill}"), job),
                    ["Selenium", "Excel"],
                )
            )
        self.assertEqual([r["matched_skills"] for r in results], [["selenium"], ["excel"]])

    def test_offline_lexical_fallback(self):
        with patch("backend.app.services.semantic_matcher._load_model", return_value=None):
            self.assertEqual(compare_documents("SQL", "SQL"), (100.0, "Text Similarity"))

    def test_offline_and_live_advice_contract(self):
        result = analyze(self.client, pdf("Skills: Selenium"), "Required: Selenium, Playwright.")
        context = result["recommendation_context"]
        with patch("httpx.AsyncClient.post", side_effect=httpx.ConnectError("offline")):
            advice = self.client.post("/recommendations", json=context).json()
            self.assertEqual(
                advice, {"source": "rules", "recommendations": result["ai_recommendations"]}
            )
        payload = {
            "done": True,
            "response": '{"project":"Test a checkout flow.","improvement":"Include the expected result."}',
        }
        reply = httpx.Response(200, json=payload, request=httpx.Request("POST", "http://localhost"))
        with patch("httpx.AsyncClient.post", return_value=reply):
            advice = self.client.post("/recommendations", json=context).json()
            self.assertEqual(advice["source"], "ollama")
            self.assertIn("playwright (required)", advice["recommendations"])
            self.assertIn("Test a checkout", advice["recommendations"])
