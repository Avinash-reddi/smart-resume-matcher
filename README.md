# Smart Resume Matcher

Smart Resume Matcher compares a PDF resume with an English job description. It shows which requirements the resume covers, where evidence is missing, and which project best demonstrates the skills the employer wants.

For example, a data analyst may describe building a Power BI dashboard under Projects but leave Power BI out of the Skills section. The matcher checks both sections and work history, so the project still counts toward skill coverage.

## What the dashboard shows

- **Match score** with the weight and points contributed by each component.
- **Skill gaps** grouped by required and preferred skills, with support for aliases such as ReactJS and React.
- **Project analysis** with matched skills and a relevance score for each identified project.
- **Experience and education** compared with the stated requirements. Overlapping jobs count only once when estimating years of experience.
- **Resume feedback** covering the summary, skills, projects, experience, and overall completeness.

The score appears as soon as analysis finishes. Ollama generates project ideas and suggested edits separately. If the model is unavailable, the dashboard labels the suggestions as rule-based.

## How the score works

| Component | Default weight | Evidence |
| --- | ---: | --- |
| Skill coverage | 60% | Required and preferred skills found across the resume |
| Semantic similarity | 20% | Similarity between the resume and job description using MiniLM embeddings |
| Project relevance | 20% | Skill coverage in the strongest matching project |

When a posting lists both required and preferred skills, they account for 80% and 20% of the skill component respectively. A single group receives the full weight. For example, a candidate who matches both required skills, SQL and Excel, but lacks the preferred skill Tableau earns 80% for skill coverage, contributing 48 points to the overall score under the default weights.

If the resume has no identifiable projects and the posting asks for no portfolio or project sample, the score uses 75% skill coverage and 25% similarity. If the matcher identifies no job skills, it uses document similarity alone. Experience and education appear separately for review.

## Technology

The React dashboard uses Vite. The Python API uses FastAPI and PyMuPDF to process uploads. ONNX Runtime runs the MiniLM model for semantic matching. Ollama runs Qwen locally for optional AI recommendations.

## Project flow

```mermaid
flowchart TD
    A[PDF resume] --> C[Extract text and identify resume sections]
    B[Job description] --> D[Identify required and preferred skills, education and experience criteria]
    C --> E[Compare the resume with the job description]
    D --> E
    E --> F[Score skills, document similarity and the strongest project]
    E --> G[Check education, experience and resume completeness]
    F --> H[Display the score, evidence and rule-based suggestions]
    G --> H
    H --> I[Request personalized advice from Ollama]
    I -->|Valid response| J[Show AI suggestions]
    I -->|Unavailable or incomplete response| K[Keep rule-based suggestions]
```

## Project structure

```text
smart-resume-matcher/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI endpoints
│   │   └── services/        # Parsing, scoring and recommendations
│   ├── models/minilm/       # Semantic matching model files
│   ├── tests/               # Automated tests
│   ├── prepare_model.py     # Model download and verification
│   └── requirements.txt     # Python dependencies
├── frontend/src/
│   ├── components/          # Upload form and result cards
│   ├── pages/               # Dashboard
│   └── services/            # API requests
└── verification/            # Sample resumes, job descriptions and results
```

## Run locally on Windows

Install Python 3.12, Node.js 24 LTS, and Git. Use PowerShell for the commands below.

### 1. Get the project

```powershell
git clone https://github.com/Avinash-reddi/smart-resume-matcher.git
Set-Location smart-resume-matcher
```

If you already extracted the ZIP, open PowerShell in the folder containing both `backend` and `frontend`. The following check should print `True` before you continue.

```powershell
Test-Path .\backend\requirements.txt
```

### 2. Set up and start the backend

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\venv\Scripts\python.exe .\backend\prepare_model.py
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

The model preparation command downloads and verifies the MiniLM files on the first run. Keep this window open. The [health check](http://127.0.0.1:8000/health) should return `{"status":"healthy"}`.

### 3. Start the frontend

Open a second PowerShell window in the same project folder.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open the local URL printed by Vite, usually [http://localhost:5173](http://localhost:5173).

### 4. Enable AI recommendations (optional)

Install and open [Ollama](https://ollama.com/download/windows). In a third PowerShell window, download the model once.

```powershell
ollama pull qwen2.5-coder:7b
```

### 5. Try a sample match

Upload [the sample data analyst resume](verification/examples/data-analytics/resume.pdf), paste [the matching job description](verification/examples/data-analytics/job-description.txt), and click **Analyze Resume**. The dashboard should match SQL, Excel, and Power BI and identify Tableau as a preferred skill gap.

Use a text-based PDF up to 10 MB and 60 pages. Scanned documents need optical character recognition (OCR) before upload.

## Start the app again

Open two PowerShell windows in the project folder. Run the backend command in the first window.

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

Run the frontend command in the second window.

```powershell
npm.cmd --prefix frontend run dev
```

Press `Ctrl+C` in each window to stop the servers.

## Test the project

Run the following commands from the project folder after setup.

```powershell
.\venv\Scripts\python.exe -m unittest discover -s backend/tests -v
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

The backend suite compares 15 synthetic resumes with 15 job descriptions across 225 pairings. It also checks skill weighting, alternative requirements, PDF errors, overlapping employment dates, and recommendation fallbacks.

[Browse the sample resumes and job descriptions](verification/examples) · [View the test report](verification/test-results.pdf)

## Author

[Ganjikunta Avinash Reddy](https://github.com/Avinash-reddi)
