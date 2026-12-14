from resume_analyzer.analysis.skill_matching import (
    MatchKind,
    analyze_skill_gaps,
    canonicalize_skill,
)
from resume_analyzer.models import JobProfile, ResumeProfile, Skill


def skill(name: str) -> Skill:
    return Skill(name=name)


def test_aliases_match_without_changing_display_names() -> None:
    result = analyze_skill_gaps(
        ResumeProfile(skills=(skill("Python3"), skill("Postgres"))),
        JobProfile(required_skills=(skill("Python"), skill("PostgreSQL"))),
    )

    assert [match.kind for match in result.required_matches] == [MatchKind.EXACT, MatchKind.EXACT]
    assert result.required_score == 1.0
    assert result.required_matches[0].resume_skill is not None
    assert result.required_matches[0].resume_skill.name == "Python3"


def test_related_match_is_not_treated_as_exact() -> None:
    result = analyze_skill_gaps(
        ResumeProfile(skills=(skill("Python"),)),
        JobProfile(required_skills=(skill("Pandas"),)),
    )

    assert result.required_matches[0].kind == MatchKind.RELATED
    assert result.required_score == 0.75


def test_missing_required_skill_is_explainable() -> None:
    result = analyze_skill_gaps(
        ResumeProfile(skills=(skill("Python"),)),
        JobProfile(required_skills=(skill("Rust"),)),
    )

    missing = result.missing_required[0]
    assert missing.kind == MatchKind.MISSING
    assert "No exact" in missing.rationale
    assert result.overall_score == 0.0


def test_canonicalization_is_case_and_separator_insensitive() -> None:
    assert canonicalize_skill("  React.js ") == "react"
    assert canonicalize_skill("AWS_Lambda") == "aws lambda"

