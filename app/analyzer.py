import time, random, os
from google import genai
from google.genai import types, errors
from schemas import MasterProfile, GapAnalysisReport
from pydantic import ValidationError

MODEL_NAME = os.getenv("LLM_MODEL", "gemini-3.8-flash")
FALLBACK_MODELS = [m.strip() for m in os.getenv("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]

def generate_with_retry(client, contents, config=None, max_attempts=4):
    models = [MODEL_NAME] + FALLBACK_MODELS
    last_err = None
    for model in models:
        for attempt in range(max_attempts):
            try:
                return client.models.generate_content(
                    model=model, contents=contents, config=config
                )
            except errors.ServerError as e:             # 5xx: retry same model
                last_err = e
                time.sleep(min(2 ** attempt, 20) + random.uniform(0, 1))
            except errors.ClientError as e:
                last_err = e
                if e.code == 429:                        # rate limit: retry
                    time.sleep(min(2 ** attempt, 20) + random.uniform(0, 1))
                elif e.code == 404:                      # model gone: skip to next model
                    break
                else:
                    raise                                # bad request/auth
    raise last_err


MODEL_NAME = os.getenv("LLM_MODEL", "gemini-2.5-flash")


def _get_client() -> genai.Client:
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise ValueError("LLM_API_KEY is missing from .env")
    return genai.Client(api_key=api_key)


def _strip_pii(profile: MasterProfile) -> dict:
    """Removes personal contact details before sending data to external APIs."""
    data = profile.model_dump()
    data.pop("contact", None)
    return data


def merge_resume_into_memory(raw_resume_text: str, existing_profile: MasterProfile) -> MasterProfile:
    client = _get_client()
    prompt = f"""
You are a structured career memory manager.
Parse the newly uploaded resume text and MERGE it into the candidate's existing MasterProfile JSON.

Rules:
1. Preserve existing roles, projects, skills, and extra_notes unless the new resume explicitly updates or supersedes them.
2. Extract contact info accurately if present in the uploaded resume; otherwise keep existing contact info.
3. Assign clean unique `id` slugs (e.g., `exp_company_year`, `proj_name`) to every experience and project item.
4. Estimate `years_duration` as a float (e.g. 1.5) for each role based on start/end dates.
5. Group skills into categories (e.g. "Databases", "Programming", "Data Engineering", "Tools"). Each category has a `category` name and a `skills` list of strings. Never return a flat list of strings.
6. Every experience needs `role`. Every education entry needs `dates` (e.g. "2019 – 2023"). Put grade/CGPA in `gpa_or_notes`. Use "" if unknown.
7. Do not invent facts that are not in the resume or existing memory.

EXISTING MEMORY:
{existing_profile.model_dump_json(indent=2)}

NEWLY UPLOADED RESUME TEXT:
{raw_resume_text}
"""
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=MasterProfile,
        temperature=0.1,
    )
    for attempt in range(2):
        response = generate_with_retry(client, contents=prompt, config=config)
        try:
            return MasterProfile.model_validate_json(response.text)
        except ValidationError:
            if attempt == 1:
                raise
    return MasterProfile.model_validate_json(response.text)


def analyze_jd_and_propose_edits(profile: MasterProfile, job_description: str) -> GapAnalysisReport:
    client = _get_client()
    sanitized_profile = _strip_pii(profile)

    prompt = f"""
You are an expert technical recruiter and LaTeX resume strategist.
Compare the candidate's sanitized MasterProfile against the Target Job Description.

Strict Rules:
1. NEVER invent or fabricate skills, tools, job titles, or years of experience the candidate does not have.
2. In `missing_hard_skills`, list specific tools, frameworks, or languages requested in the JD that are absent from the profile.
3. Compare required years of experience in the JD against the candidate's actual history honestly in `experience_gap_verdict`.
4. In `bullet_proposals`, rewrite bullets for the most relevant experience/project entries using strong action verbs and keywords from the JD, strictly grounded in the candidate's real work and `extra_notes`.
5. Keep bullet lengths concise (1-2 lines each) so the final LaTeX CV stays compact.

CANDIDATE PROFILE (PII STRIPPED):
{sanitized_profile}

TARGET JOB DESCRIPTION:
{job_description}
"""
    response = generate_with_retry(
        client,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GapAnalysisReport,
            temperature=0.2,
        ),
    )
    return GapAnalysisReport.model_validate_json(response.text)