```markdown
# Custom Resume Builder & JD Gap Analyzer

A lightweight, self-hosted AI resume tailoring and LaTeX PDF compilation pipeline built with **Python**, **Streamlit**, **Google Gemini (Structured Outputs)**, **Jinja2**, and **Tectonic** inside a single Docker container[cite: 40].

Instead of regenerating a resume from scratch on every job application—or risking AI hallucinations—this tool maintains a persistent structured career profile (`master_profile.json`), audits your profile against any Job Description (JD), lets you approve or edit every proposed bullet point, and compiles a clean LaTeX CV (`.tex` + `.pdf`) locally[cite: 40].

---

## Key Features

- **Persistent Career Memory (`master_profile.json`):** Upload resumes in `.pdf`, `.docx`, `.txt`, or `.tex` format anytime to extract and merge experience, projects, education, skills, publications, certifications, and languages without wiping older history[cite: 25, 40]. You can also append standalone career facts/metrics on the fly[cite: 40].
- **PII Stripping Before Cloud Calls:** Personal contact details (name, email, phone, links) are stripped from the JSON payload before sending profile data to the Gemini API and injected back locally right before LaTeX compilation[cite: 40].
- **Deterministic JD Gap Analysis:** Uses Pydantic schemas (`MasterProfile` and `GapAnalysisReport`) with Gemini Structured Outputs to evaluate:
  - Alignment score (`0–100%`)
  - Missing hard skills, tools, and domain keywords
  - Years-of-experience comparison and seniority verdict
  - Grounded bullet-point rewrites tailored to the target JD[cite: 40]
- **Human-in-the-Loop Approval Gate:** Review, toggle, and manually edit every proposed bullet rewrite before rendering so no unverified claim ever enters your CV[cite: 40].
- **Local LaTeX Compilation with Tectonic:** Renders your Jinja2-templated `naman_cv.tex` (with automatic special-character escaping for `&`, `%`, `$`, `#`, `_`, etc.) and compiles it to a PDF via a statically linked Tectonic binary—automatically checking page count to warn if bullets overflow past 1 page[cite: 28, 35, 40].
- **Resilient Retry & Model Fallback:** Automatically retries transient `503` / `429` API spikes with exponential backoff and falls back across configured secondary Gemini models[cite: 33].

---

## Architecture & Directory Structure

```text
custom_resume_builder/
├── docker-compose.yml          # Single-container orchestration & volume mounts
├── .env                        # API keys & model configuration (git-ignored)
├── .gitignore                  # Excludes secrets, personal profile data & caches
├── app/
│   ├── Dockerfile              # Python 3.12 (Debian Trixie) + musl Tectonic binary
│   ├── requirements.txt        # Streamlit, google-genai, Pydantic, PyMuPDF, Jinja2
│   ├── main.py                 # Streamlit 2-tab UI (Persistent Memory & JD Audit/Build)
│   ├── schemas.py              # Pydantic models for MasterProfile & GapAnalysisReport
│   ├── memory_manager.py       # PDF/DOCX/TXT ingestion & master_profile.json persistence
│   ├── analyzer.py             # Gemini merge, gap analysis, PII stripping & retry logic
│   └── tex_builder.py          # Single-pass LaTeX escaping, Jinja2 render & Tectonic build
├── templates/
│   └── naman_cv.tex            # Jinja2-templated LaTeX CV (\VAR{...} & \BLOCK{...})
└── data/                       # Local persistent volume (git-ignored)
    ├── master_profile.json     # Your stored career memory
    ├── tectonic_cache/         # Cached LaTeX .sty packages across container rebuilds
    └── output/                 # Generated tailored .tex and .pdf builds

```

---

## Prerequisites

* **Docker** & **Docker Compose** (Docker Desktop on Windows/macOS, or Docker Engine + Compose plugin on Linux)
* A **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)


* Internet access on the first PDF build so Tectonic can download required LaTeX packages into `data/tectonic_cache/`



---

## Installation & Setup

### 1. Clone the Repository

```bash
git clone [https://github.com/Manis7733/custom_resume_builder.git](https://github.com/Manis7733/custom_resume_builder.git)
cd custom_resume_builder

```

### 2. Configure Environment Variables

Create a `.env` file in the root directory (`custom_resume_builder/.env`):

```env
LLM_PROVIDER=gemini
LLM_API_KEY=your_gemini_api_key_here
LLM_MODEL=gemini-3.8-flash
LLM_FALLBACK_MODELS=gemini-3.7-flash,gemini-3.5-flash-lite

```

> **Security Note:** `.env` and `data/` are excluded in `.gitignore`. Never commit your API key or `data/master_profile.json` to a public repository.
> 
> 

### 3. Create Local Data Directories

```bash
mkdir -p data/tectonic_cache data/output

```

### 4. Build and Start the Container

```bash
docker compose up -d --build

```

Verify the container is healthy and Tectonic is working:

```bash
docker logs resume-builder --tail 20
docker exec resume-builder tectonic --version

```

Open **`http://localhost:8501`** in your browser.

---

## Usage Workflow

### Tab 1: Persistent Memory

1. **Seed or Update Your Profile:** Upload an existing resume (`.pdf`, `.docx`, `.txt`, or `.tex`) and click **Extract & Merge into Memory**.


2. **Add Incremental Facts:** Use **Add Quick Memory Fact** to store specific metrics, tools, or achievements (e.g., *"Reduced API p99 latency by 40% using Redis caching"*) that future JD audits can draw from.


3. **Inspect Stored Memory:** Review the live `master_profile.json` viewer on the right panel to verify dates, metrics, and contact details.



### Tab 2: JD Gap Audit & Build CV

1. **Enter Target Details:** Provide a **Target Role Label** (used for naming output files) and paste the **Job Description**.


2. **Run Gap Analysis:** Click **Run Gap Analysis** to view your alignment score, missing hard/soft skills, years-of-experience verdict, and proposed bullet rewrites.


3. **Approve & Edit Bullets:** Expand each role or project, uncheck any unwanted changes, and refine bullet wording directly in the text boxes.


4. **Compile CV:** Click **Approve & Compile Naman CV (.tex + .pdf)**.


* If the PDF exceeds 1 page, a warning banner will alert you so you can trim 1–2 bullets and recompile.


* Download either the raw `.tex` source or the compiled `.pdf` directly from the UI (copies are also saved in `data/output/`).





---

## Development & Customization

Because `docker-compose.yml` bind-mounts `./app:/app` and `./templates:/app/templates`:

* **Python / UI Edits (`app/*.py`):** Save your changes locally and refresh `http://localhost:8501`—Streamlit hot-reloads automatically.


* **LaTeX Template Edits (`templates/naman_cv.tex`):** Uses custom Jinja2 delimiters (`\VAR{...}` for variables, `\BLOCK{...}` for loops/conditionals, `\#{...}` for comments) so template syntax never collides with standard LaTeX `{}` braces.


* **Environment or Dependency Changes (`.env` or `app/requirements.txt`):**
```bash
docker compose up -d --build --force-recreate

```



---

## Troubleshooting

* **`404 NOT_FOUND` on Gemini Model:** Update `LLM_MODEL` and `LLM_FALLBACK_MODELS` in `.env` to models active on your API key, then run `docker compose up -d --force-recreate`.


* **`503 UNAVAILABLE` / High Demand Spikes:** Ensure `LLM_FALLBACK_MODELS` is set in `.env` so `analyzer.py` automatically fails over to secondary Flash/Flash-Lite models.


* **First PDF Compile Takes ~15–30 Seconds:** Normal on the very first run while Tectonic fetches LaTeX packages (`fontawesome5`, etc.) into `data/tectonic_cache/`. Subsequent builds finish in ~1–2 seconds.


* **Output Exceeds 1 Page:** Uncheck a less-relevant project or shorten 1–2 bullets in the approval step and click **Approve & Compile** again.



```

---

### Push `README.md` to GitHub
Once saved in `D:\custom_resume_builder\README.md`:

```bash
git add README.md
git commit -m "Add comprehensive README with architecture, setup, and usage guide"
git push origin main

```
