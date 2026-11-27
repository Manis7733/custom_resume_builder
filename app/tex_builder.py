import re
import subprocess
from datetime import datetime
from pathlib import Path
import fitz
from jinja2 import Environment, FileSystemLoader
from schemas import MasterProfile

TEMPLATES_DIR = Path("/app/templates")
OUTPUT_DIR = Path("/app/data/output")

# Single-pass escaping. The old chain of re.sub calls escaped the braces that the
# backslash rule had just produced, turning \textbackslash{} into \textbackslash\{\}.
_LATEX_MAP = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_RE = re.compile("|".join(re.escape(k) for k in _LATEX_MAP))


def escape_latex(value):
    if isinstance(value, str):
        return _LATEX_RE.sub(lambda m: _LATEX_MAP[m.group()], value)
    elif isinstance(value, list):
        return [escape_latex(item) for item in value]
    elif isinstance(value, dict):
        return {k: escape_latex(v) for k, v in value.items()}
    return value


def build_naman_cv(profile: MasterProfile, role_tag: str = "tailored") -> tuple[Path, Path, int]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_tag = re.sub(r"[^a-zA-Z0-9_-]", "_", role_tag)[:30]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"cv_{safe_tag}_{timestamp}"

    tex_path = OUTPUT_DIR / f"{base_name}.tex"
    pdf_path = OUTPUT_DIR / f"{base_name}.pdf"

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        autoescape=False,
    )

    template = env.get_template("naman_cv.tex")
    escaped_context = escape_latex(profile.model_dump())
    rendered_tex = template.render(**escaped_context)
    tex_path.write_text(rendered_tex, encoding="utf-8")

    result = subprocess.run(
        ["tectonic", "-X", "compile", str(tex_path), "--outdir", str(OUTPUT_DIR)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Tectonic compilation failed:\n{result.stderr}\n{result.stdout}")

    doc = fitz.open(str(pdf_path))
    page_count = len(doc)
    doc.close()

    return tex_path, pdf_path, page_count