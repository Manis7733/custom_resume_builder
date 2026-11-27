from pydantic import BaseModel, Field, field_validator


class ContactInfo(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""          # city only, e.g. "Mumbai, India"
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""


class ExperienceItem(BaseModel):
    id: str = Field(default="", description="Short unique slug, e.g. exp_cdac_2024")
    company: str = ""
    role: str = ""
    employment_type: str = Field(default="", description="e.g. Full-time, Internship")
    location: str = ""
    start_date: str = Field(default="", description="e.g. 09/2024")
    end_date: str = Field(default="", description="e.g. 04/2023 or Present")
    years_duration: float = Field(default=0.0, description="Approximate duration in years")
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    id: str = Field(default="", description="Short unique slug, e.g. proj_aml_detection")
    name: str = ""
    tech_stack: str = Field(default="", description="Comma-separated technologies")
    link: str = ""
    date: str = ""
    bullets: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = Field(default="", description="e.g. B.Tech, PG-DBDA")
    field_of_study: str = Field(default="", description="e.g. Computer Science and Engineering")
    location: str = ""
    dates: str = Field(default="", description="e.g. 07/2019 – 07/2023")
    gpa_or_notes: str = Field(default="", description="CGPA/grade or short note")
    highlights: list[str] = Field(
        default_factory=list, description="Coursework or program focus, one short line each"
    )


class SkillCategory(BaseModel):
    category: str = ""
    skills: list[str] = Field(default_factory=list)


class LanguageItem(BaseModel):
    language: str = ""
    proficiency: str = Field(default="", description="e.g. 80/100, Fluent, Native")


class PublicationItem(BaseModel):
    title: str = ""
    authors: str = Field(default="", description="Authors in original order, comma-separated")
    venue: str = ""
    date: str = ""
    summary: str = ""
    link: str = ""


class MasterProfile(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[SkillCategory] = Field(default_factory=list)
    languages: list[LanguageItem] = Field(default_factory=list)
    publications: list[PublicationItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    extra_notes: list[str] = Field(
        default_factory=list,
        description="Persistent facts/achievements added manually over time",
    )

    @field_validator("skills", mode="before")
    @classmethod
    def _wrap_flat_skills(cls, v):
        """Old saved profiles stored skills as a flat list of strings; wrap them in one category."""
        if isinstance(v, list) and v and all(isinstance(s, str) for s in v):
            return [{"category": "Skills", "skills": v}]
        return v


class BulletProposal(BaseModel):
    target_id: str = Field(description="Matching id from experience or projects")
    target_title: str = Field(description="Company/Role or Project Name")
    original_bullets: list[str] = Field(default_factory=list)
    tailored_bullets: list[str] = Field(default_factory=list)
    rationale: str = Field(
        default="", description="Why these edits align better with the JD without fabricating facts"
    )


class GapAnalysisReport(BaseModel):
    match_score: int = Field(ge=0, le=100, description="Estimated alignment percentage")
    missing_hard_skills: list[str] = Field(default_factory=list)
    missing_soft_skills_or_domain: list[str] = Field(default_factory=list)
    experience_years_required: str = Field(description="What the JD asks for, e.g., '3-5 years in backend systems'")
    experience_years_assessed: str = Field(description="What the candidate's profile shows")
    experience_gap_verdict: str = Field(description="Clear comparison of years & seniority gap")
    recommended_skill_order: list[SkillCategory] = Field(default_factory=list)
    bullet_proposals: list[BulletProposal] = Field(default_factory=list)