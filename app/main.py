import copy
from google.genai import errors as genai_errors
import streamlit as st
from memory_manager import (
    load_profile,
    save_profile,
    extract_text_from_upload,
    add_memory_note,
)
from analyzer import merge_resume_into_memory, analyze_jd_and_propose_edits
from tex_builder import build_naman_cv

st.set_page_config(page_title="In-House Resume Builder", layout="wide")
st.title("Custom Resume Builder & Gap Analyzer")

if "profile" not in st.session_state:
    st.session_state.profile = load_profile()
if "gap_report" not in st.session_state:
    st.session_state.gap_report = None

tab_memory, tab_tailor = st.tabs(["1. Persistent Memory", "2. JD Gap Audit & Build CV"])

# --- TAB 1: PERSISTENT MEMORY ---

with tab_memory:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Upload / Merge Resume Anytime")
        uploaded_files = st.file_uploader(
            "Upload PDF, DOCX, TXT, or TEX",
            type=["pdf", "docx", "txt", "tex"],
            accept_multiple_files=True,
        )
        if uploaded_files and st.button("Extract & Merge into Memory", type="primary"):
            with st.spinner(f"Parsing and merging {len(uploaded_files)} file(s) into persistent memory..."):
                current_profile = st.session_state.profile
                for uploaded in uploaded_files:
                    raw_text = extract_text_from_upload(uploaded.name, uploaded.read())
                    current_profile = merge_resume_into_memory(raw_text, current_profile)
                save_profile(current_profile)
                st.session_state.profile = current_profile
                st.success(f"Memory updated from {len(uploaded_files)} file(s)!")

        st.subheader("Add Quick Memory Fact")
        new_notes = st.text_area(
            "Add detailed accomplishments, project context, or multiple bullet points (one fact per line):",
            placeholder=(
                "e.g., Reduced API p99 latency by 40% using Redis caching.\n"
                "Led migration of 12 microservices to Kubernetes with zero downtime."
            ),
            height=140,
        )
        if st.button("Save Fact to Memory") and new_notes.strip():
            lines = [line.strip() for line in new_notes.splitlines() if line.strip()]
            for line in lines:
                st.session_state.profile = add_memory_note(line)
            st.success(f"Saved {len(lines)} fact(s) to persistent memory.")

    with col2:
        st.subheader("Stored Master Profile (`master_profile.json`)")
        st.json(st.session_state.profile.model_dump())

# --- TAB 2: JD AUDIT & HUMAN APPROVAL ---
with tab_tailor:
    # role_tag = st.text_input("Target Role Label (for output filename)", value="Backend_Engineer")
    role_tag = st.text_area("Target Role Label (for output filename)", value="Backend_Engineer",height=140)
    jd_text = st.text_area("Paste Job Description", height=220)

    if st.button("Run Gap Analysis", type="primary", disabled=not jd_text.strip()):
        with st.spinner("Auditing skills, years of experience, and drafting tailored bullets..."):
            try:
                st.session_state.gap_report = analyze_jd_and_propose_edits(
                    st.session_state.profile, jd_text
                )
            except genai_errors.ServerError:
                st.error("All models are busy right now. Wait a minute and click Run Gap Analysis again. Your JD text is kept.")
            except genai_errors.ClientError as e:
                st.error(f"Model request failed: {e}")

    report = st.session_state.gap_report
    if report:
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("JD Alignment Score", f"{report.match_score}%")
        m2.metric("JD Experience Ask", report.experience_years_required)
        m3.metric("Your Assessed Experience", report.experience_years_assessed)

        st.info(f"**Experience Gap Verdict:** {report.experience_gap_verdict}")

        g1, g2 = st.columns(2)
        with g1:
            st.warning("**Missing Hard Skills / Tools:**\n" + ("\n".join(f"- {s}" for s in report.missing_hard_skills) or "- None"))
        with g2:
            st.warning("**Missing Domain / Soft Skills:**\n" + ("\n".join(f"- {s}" for s in report.missing_soft_skills_or_domain) or "- None"))

        st.subheader("Approve & Edit Tailored Bullets Before Building")
        approved_edits = {}
        for idx, prop in enumerate(report.bullet_proposals):
            with st.expander(f"{prop.target_title} (`{prop.target_id}`)", expanded=True):
                st.caption(f"Rationale: {prop.rationale}")
                approve = st.checkbox("Approve changes for this entry", value=True, key=f"chk_{idx}")
                edited_text = st.text_area(
                    "Tailored Bullets (one per line — editable)",
                    value="\n".join(prop.tailored_bullets),
                    height=120,
                    key=f"txt_{idx}",
                )
                if approve:
                    approved_edits[prop.target_id] = [
                        line.strip() for line in edited_text.splitlines() if line.strip()
                    ]

        if st.button("Approve & Compile Naman CV (.tex + .pdf)", type="primary"):
            curated_profile = copy.deepcopy(st.session_state.profile)
            for exp in curated_profile.experience:
                if exp.id in approved_edits:
                    exp.bullets = approved_edits[exp.id]
            for proj in curated_profile.projects:
                if proj.id in approved_edits:
                    proj.bullets = approved_edits[proj.id]
            if report.recommended_skill_order:
                curated_profile.skills = report.recommended_skill_order

            try:
                with st.spinner("Rendering Naman CV .tex and compiling PDF via Tectonic..."):
                    tex_path, pdf_path, pages = build_naman_cv(curated_profile, role_tag)
                if pages > 1:
                    st.warning(f"Compiled PDF is {pages} pages. Consider trimming 1-2 bullets above to fit 1 page.")
                else:
                    st.success("Compiled cleanly onto 1 page!")

                d1, d2 = st.columns(2)
                d1.download_button("Download .tex Source", tex_path.read_bytes(), file_name=tex_path.name)
                d2.download_button("Download Compiled .pdf", pdf_path.read_bytes(), file_name=pdf_path.name, mime="application/pdf")
            except Exception as exc:
                st.error(str(exc))