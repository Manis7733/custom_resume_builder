import json
from pathlib import Path
import fitz  # PyMuPDF
from docx import Document
from schemas import MasterProfile

PROFILE_PATH = Path("/app/data/master_profile.json")


def extract_text_from_upload(filename: str, file_bytes: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        return "\n".join(page.get_text("text") for page in doc)
    elif ext == ".docx":
        import io
        doc = Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    else:
        return file_bytes.decode("utf-8", errors="ignore")


def load_profile() -> MasterProfile:
    if not PROFILE_PATH.exists():
        return MasterProfile()
    data = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    return MasterProfile.model_validate(data)


def save_profile(profile: MasterProfile) -> None:
    PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROFILE_PATH.write_text(profile.model_dump_json(indent=2), encoding="utf-8")


def add_memory_note(note: str) -> MasterProfile:
    profile = load_profile()
    cleaned = note.strip()
    if cleaned and cleaned not in profile.extra_notes:
        profile.extra_notes.append(cleaned)
        save_profile(profile)
    return profile