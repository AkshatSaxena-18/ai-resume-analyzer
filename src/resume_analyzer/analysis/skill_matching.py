"""Explainable skill matching and gap analysis."""

from enum import StrEnum

from pydantic import BaseModel, Field

from resume_analyzer.models import JobProfile, ResumeProfile, Skill


class MatchKind(StrEnum):
    EXACT = "exact"
    RELATED = "related"
    MISSING = "missing"


class SkillMatch(BaseModel):
    job_skill: Skill
    resume_skill: Skill | None = None
    kind: MatchKind
    confidence: float = Field(ge=0, le=1)
    rationale: str


class SkillGapAnalysis(BaseModel):
    required_matches: tuple[SkillMatch, ...] = ()
    preferred_matches: tuple[SkillMatch, ...] = ()
    required_score: float = Field(ge=0, le=1)
    preferred_score: float = Field(ge=0, le=1)
    overall_score: float = Field(ge=0, le=1)

    @property
    def missing_required(self) -> tuple[SkillMatch, ...]:
        return tuple(match for match in self.required_matches if match.kind == MatchKind.MISSING)

    @property
    def missing_preferred(self) -> tuple[SkillMatch, ...]:
        return tuple(match for match in self.preferred_matches if match.kind == MatchKind.MISSING)


# This intentionally stays small and reviewable. It is a seed taxonomy, not a
# claim that all technologies are interchangeable.
ALIASES: dict[str, str] = {
    "js": "javascript",
    "javascript es6": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "react.js": "react",
    "reactjs": "react",
    "node.js": "node",
    "nodejs": "node",
    "amazon web services": "aws",
    "google cloud platform": "gcp",
}

RELATED: dict[str, tuple[str, ...]] = {
    "aws lambda": ("serverless",),
    "azure functions": ("serverless",),
    "google cloud functions": ("serverless",),
    "pandas": ("python",),
    "scikit-learn": ("python",),
}


def canonicalize_skill(name: str) -> str:
    """Return a stable comparison key without changing displayed skill names."""

    normalized = " ".join(name.casefold().replace("_", " ").split())
    return ALIASES.get(normalized, normalized)


def analyze_skill_gaps(resume: ResumeProfile, job: JobProfile) -> SkillGapAnalysis:
    """Match job skills against resume skills with explicit evidence."""

    resume_by_key = {canonicalize_skill(skill.name): skill for skill in resume.skills}
    required = _match_group(job.required_skills, resume_by_key, resume.skills)
    preferred = _match_group(job.preferred_skills, resume_by_key, resume.skills)
    required_score = _coverage(required)
    preferred_score = _coverage(preferred)
    overall_score = (
        (required_score * 0.75) + (preferred_score * 0.25)
        if job.preferred_skills
        else required_score
    )
    return SkillGapAnalysis(
        required_matches=tuple(required),
        preferred_matches=tuple(preferred),
        required_score=required_score,
        preferred_score=preferred_score,
        overall_score=overall_score,
    )


def _match_group(
    requested: tuple[Skill, ...],
    resume_by_key: dict[str, Skill],
    resume_skills: tuple[Skill, ...],
) -> list[SkillMatch]:
    matches: list[SkillMatch] = []
    for job_skill in requested:
        job_key = canonicalize_skill(job_skill.name)
        if job_key in resume_by_key:
            matches.append(
                SkillMatch(
                    job_skill=job_skill,
                    resume_skill=resume_by_key[job_key],
                    kind=MatchKind.EXACT,
                    confidence=1.0,
                    rationale="Canonical skill names match.",
                )
            )
            continue
        related = _find_related(job_key, resume_skills)
        if related is not None:
            matches.append(
                SkillMatch(
                    job_skill=job_skill,
                    resume_skill=related,
                    kind=MatchKind.RELATED,
                    confidence=0.75,
                    rationale=(
                        "The resume contains a configured related skill; verify depth manually."
                    ),
                )
            )
            continue
        matches.append(
            SkillMatch(
                job_skill=job_skill,
                kind=MatchKind.MISSING,
                confidence=0.0,
                rationale="No exact or configured related skill was found.",
            )
        )
    return matches


def _find_related(
    job_key: str,
    resume_skills: tuple[Skill, ...],
) -> Skill | None:
    related_keys = set(RELATED.get(job_key, ()))
    for resume_skill in resume_skills:
        if canonicalize_skill(resume_skill.name) in related_keys:
            return resume_skill
    return None


def _coverage(matches: list[SkillMatch]) -> float:
    if not matches:
        return 1.0
    return sum(match.confidence for match in matches) / len(matches)

