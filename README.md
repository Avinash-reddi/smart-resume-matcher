# Smart Resume Matcher

Upload a text-based PDF resume and paste an English job description. The React dashboard shows an estimated match, matched and missing skills, the most relevant project, experience and education evidence, five resume checks and tailored recommendations.

## Run locally

Install Python 3.12, Node.js 24 LTS and Git. From a terminal, get the current source:

```sh
git clone https://github.com/Avinash-reddi/smart-resume-matcher.git
cd smart-resume-matcher
```

If you downloaded a ZIP instead, extract it and open the inner folder containing both `backend` and `frontend`. In PowerShell, `Test-Path .\backend\requirements.txt` should print `True`.

**1. Start the backend on Windows PowerShell**

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\venv\Scripts\python.exe .\backend\prepare_model.py
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

Keep this terminal open. Visit http://127.0.0.1:8000/health and look for `{"status":"healthy"}`. The requirements file selects PyMuPDF 1.26.6 on Windows to address the missing `mupdf` import seen with 1.28.2.

**Start the backend on macOS or Linux**

```sh
python3 -m venv venv
venv/bin/python -m pip install -r backend/requirements.txt
venv/bin/python backend/prepare_model.py
venv/bin/python -m uvicorn backend.app.main:app --port 8000
```

**2. Start the frontend in a second terminal opened in the project folder**

```sh
cd frontend
npm ci
npm run dev
```

On Windows PowerShell, use `npm.cmd ci` and `npm.cmd run dev` if PowerShell blocks npm.ps1. Keep the second terminal open. Open the local address printed by Vite, usually http://localhost:5173. The backend exposes its API documentation at http://127.0.0.1:8000/docs.

**3. Enable local AI suggestions**

Install Ollama, start it, and download the default model. If the desktop app already runs the Ollama service, only the pull command is needed.

```sh
ollama pull qwen2.5-coder:7b
```

The app immediately shows suggestions based on the analysis. It requests additional advice from Ollama separately, then updates the recommendations card. If generation fails or times out, the card identifies the rule-based suggestions. `OLLAMA_MODEL` can select another installed model with structured-output support. `OLLAMA_URL` defaults to `http://127.0.0.1:11434/api/generate`.

**4. Test one match.** Upload `verification/examples/data-analytics/resume.pdf`, paste the accompanying `job-description.txt`, and click **Analyze Resume**. The score appears first. The recommendations badge identifies live AI or rule-based advice.

## Free deployment with Vercel and Render

For a personal, noncommercial demo, Vercel Hobby serves the React website and a Render Free web service runs Python and MiniLM. Visitors can use scoring, skill gaps, project analysis and rule-based recommendations while your computer is off. The 7B Ollama model needs a separate inference host. The free Render setup below uses the built-in rule-based recommendations.

**1. Deploy the backend on Render**

1. Sign in at [Render](https://dashboard.render.com/) and select **New → Web Service**.
2. Connect this GitHub repository, select branch `main`, and choose **Python 3**. Leave **Root Directory** empty.
3. Enter the following settings:

   | Setting | Value |
   |---|---|
   | Instance type | **Free** |
   | Build Command | `python -m pip install -r backend/requirements.txt && python backend/prepare_model.py` |
   | Start Command | `python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT` |
   | Health Check Path | `/health` |
   | Environment variable | `PYTHON_VERSION=3.12.10` |

4. Click **Deploy Web Service**. Copy your actual HTTPS service URL, open it with `/health` appended, and confirm it returns `{"status":"healthy"}`.

**2. Deploy the frontend on Vercel**

1. Sign in at [Vercel](https://vercel.com/new), use a **Hobby** account, and import this GitHub repository.
2. Select **Vite**, set **Root Directory** to `frontend`, choose Node.js **24.x**, set the build command to `npm run build` and the output directory to `dist`.
3. Under **Environment Variables**, add `VITE_API_BASE_URL` with your Render HTTPS service URL, for example `https://your-service.onrender.com`. Use the base address without `/health` or `/api`.
4. Click **Deploy** and copy the production URL, for example `https://your-project.vercel.app`.

**3. Connect the two and verify the public website**

1. In Render, open your web service → **Environment**. Add `FRONTEND_ORIGIN` with the exact Vercel production URL, including `https://`. Save and redeploy.
2. Open that same Vercel URL in a private browser window. Submit the sample analytics resume and job above. Confirm the score, skill list and recommendations render. **Rule-based advice** is expected for this setup.
3. If the API URL changes, update `VITE_API_BASE_URL` and redeploy Vercel. If the website domain changes, update `FRONTEND_ORIGIN` and redeploy Render. A separate Vercel preview URL has a different browser origin.

**Cost and availability.** Use the free tiers, leave paid add-ons disabled, and keep payment details off Render if you want free services to suspend when applicable free allowances run out. Render pools 750 free instance hours per workspace each month and puts idle services to sleep after 15 minutes. The first request after sleep may take about a minute. Provider quotas, signup eligibility and personal-use terms apply. Hugging Face currently requires a paid plan to create a compute-backed Docker Space. [Render free limits](https://render.com/docs/free) · [Vercel Hobby terms](https://vercel.com/docs/plans/hobby) · [Hugging Face Spaces plans](https://huggingface.co/docs/hub/spaces-overview#hardware-resources)

**Optional: show live Ollama advice in a free public demo**

For a temporary demonstration, you can point the Vercel frontend at the API on your Windows computer. Your computer supplies the compute and must stay awake with Ollama and the backend running.

1. Complete the local setup above, including `ollama pull qwen2.5-coder:7b`. In the backend terminal, stop Uvicorn with **Ctrl+C**, then run these from the project root (substitute your actual Vercel production URL):

   ```powershell
   $env:FRONTEND_ORIGIN = "https://your-project.vercel.app"
   .\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   ```

2. Install Cloudflare's tunnel client with `winget install --id Cloudflare.cloudflared -e`. In a new PowerShell window run `cloudflared tunnel --url http://127.0.0.1:8000`. This exposes the matcher API publicly for the demo. Keep Ollama itself on localhost.
3. Copy the printed HTTPS `trycloudflare.com` address into Vercel's `VITE_API_BASE_URL`, then redeploy Vercel. Submit a sample and wait for **AI Powered**. Each new tunnel gets a new address. To restore the always-hosted scoring setup, set the variable back to the Render URL and redeploy. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

## Interpreting the results

| Component | Normal weight | What it measures |
|---|---:|---|
| Skill matching | 60% | Coverage of requirements across the resume, including work and projects. Required skills receive 80% of this component and preferred skills 20%. A single group receives the full weight. |
| Semantic similarity | 20% | Cosine similarity of MiniLM embeddings for the resume and posting, clipped to 0–100. Longer documents are split into chunks, sampling up to eight per document. |
| Project relevance | 20% | Coverage in the strongest identified project. Required and preferred skills are weighted 70/30 when both are present. |

The dashboard displays each component's actual weight and contribution. If a resume has no identifiable projects and the job does not ask for a portfolio or project sample, the app redistributes the project weight. If the parser finds no job skills, the app gives a text-comparison estimate with the similarity method identified on the page. Experience and education appear separately. A displayed score measures textual evidence for the posting. Hiring outcomes and recruiter ratings require separate validation.

The matcher recognizes common skill aliases and concise unfamiliar terms in explicit skill lists. It handles simple “Selenium or Cypress” alternatives. A mention in a tools list carries the same skill credit as a mention in a work description. English wording, multi-column reading order, complex alternatives, unusual education or work-history formats and skills expressed entirely by implication can affect results.

The PDF reader accepts up to 10 MiB and 60 pages per resume. Image-only files need OCR. The app parses uploaded PDFs in memory. The recommendation request sends the local model a short summary of the job title, skill gaps, strongest project and suggested edit.

## Semantic model

The release ZIP includes the quantized CPU ONNX export and tokenizer for `sentence-transformers/all-MiniLM-L6-v2`. The setup command checks both files and downloads missing or mismatched copies from the pinned upstream revision. When you use a source checkout, run that command before starting the API for embedding-based scoring. Without the model files, the score breakdown labels the fallback “Text Similarity” and uses word overlap. Restart the backend after installing the files. Attribution and the Apache 2.0 license are in `backend/models/minilm/`.

## API and verification

- `POST /analyze` accepts multipart fields `file` and `job_description`. It returns the score, breakdown, evidence, immediate suggestions and `recommendation_context`.
- `POST /recommendations` accepts that context as JSON. Its `source` field is `ollama` or `rules`.
- `POST /resume/upload`, `POST /job/description`, `POST /match` and `GET /health` are also available.
- Vite proxies `/api` to the backend. Set `MATCHER_BACKEND_URL` for another backend port. For a static frontend deployment, route `/api/*` to FastAPI with the prefix stripped, or set `VITE_API_BASE_URL` at build time and configure the API origin as needed.

Run the following with the backend environment active. The suite generates 15 synthetic PDF resumes and checks all 225 resume–job combinations, plus targeted scoring and error-handling regressions.

```sh
python -m unittest discover -s backend/tests -v
cd frontend
npm run lint
npm run build
```

The release ZIP includes the test PDFs, job descriptions and measured results in `verification/`.

## Author

Ganjikunta Avinash Reddy · https://github.com/Avinash-reddi
