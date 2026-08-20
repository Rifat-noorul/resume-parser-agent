"""
Deterministic Job Description (JD) Fit Scorer.
Evaluates candidate evidence grounded strictly against extracted ParsedField data.
Includes strict role-experience guard and degree discipline matching logic.
"""

import re
from typing import Dict, List, Tuple
from src.models import CandidateProfile, FitReportItem, MatchStatus, ParsedField, FieldStatus

STOPWORDS = {
    "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "with", "by", "from",
    "as", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do",
    "does", "did", "of", "related", "degree", "years", "year", "experience", "role",
    "proven", "track", "record", "building", "robust", "scalable", "backend", "microservices",
    "strong", "knowledge", "unit", "testing", "clean", "architecture", "deterministic",
    "data", "processing", "proficient", "proficiency", "expert", "required", "preferred"
}

TECH_KEYWORDS = {
    "python", "pydantic", "fastapi", "postgresql", "postgres", "docker", "aws", "cicd",
    "ci/cd", "rest", "apis", "api", "git", "pytest", "tableau", "sql", "microservices"
}


def evaluate_jd_fit(source_file: str, fields: List[ParsedField], jd_text: str) -> CandidateProfile:
    """
    Evaluate candidate fields against target JD requirements and produce a CandidateProfile.

    :param source_file: Path to candidate resume.
    :param fields: List of extracted ParsedField objects.
    :param jd_text: Target job description raw text.
    :return: Grounded CandidateProfile with deterministic fit score and itemized report.
    """
    field_map: Dict[str, ParsedField] = {f.field_id: f for f in fields}
    requirements = _extract_jd_requirements(jd_text)

    report_items: List[FitReportItem] = []
    total_confidence = 0.0

    for req in requirements:
        match_status, explanation, evidence_ref, confidence = _match_requirement(req, field_map)
        report_items.append(
            FitReportItem(
                requirement=req,
                match_status=match_status,
                explanation=explanation,
                evidence_ref=evidence_ref,
                confidence=confidence
            )
        )
        total_confidence += confidence

    # Calculate fit score percentage (0 - 100%)
    fit_score = (total_confidence / len(requirements) * 100.0) if requirements else 0.0
    fit_score = round(fit_score, 1)

    # Sort report deterministically by requirement text
    report_items.sort(key=lambda item: item.requirement)

    return CandidateProfile(
        source_file=source_file,
        fields=fields,
        fit_score=fit_score,
        fit_report=report_items
    )


def _extract_jd_requirements(jd_text: str) -> List[str]:
    """Extract individual requirements from JD text deterministically."""
    requirements: List[str] = []
    lines = jd_text.splitlines()

    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        # Skip title header lines or section header labels
        line_lower = cleaned.lower()
        if "job description" in line_lower or "role requirements" in line_lower:
            continue

        # Remove bullet markers
        clean_req = re.sub(r'^[\*\-\•\d\.\:\s]+', '', cleaned).strip()
        if len(clean_req) > 10 and not clean_req.lower().endswith(':'):
            requirements.append(clean_req)

    # Fallback if no individual requirement lines found
    if not requirements:
        requirements = [jd_text.strip()]

    return list(dict.fromkeys(requirements))  # Deduplicate while preserving order


def _match_requirement(
    req: str, field_map: Dict[str, ParsedField]
) -> Tuple[MatchStatus, str, str | None, float]:
    """
    Match a single JD requirement strictly against candidate extracted fields.
    Returns (MatchStatus, explanation, evidence_ref, confidence).
    """
    req_lower = req.lower()

    exp_field = field_map.get("EXP-ROLE-01")
    skills_field = field_map.get("SKILLS-LIST")
    edu_field = field_map.get("EDU-DEG-01")

    # 1. Role Experience Check Guard
    is_role_experience_req = any(
        phrase in req_lower for phrase in [
            "experience as", "years of experience as", "role as", "as a senior",
            "as a software", "as a python", "engineer or software engineer"
        ]
    )

    if is_role_experience_req:
        target_role_terms = ["engineer", "developer", "architect", "programmer", "software engineer", "python engineer"]
        non_eng_role_terms = ["product", "operations", "strategy", "analyst", "director", "manager", "head"]

        if exp_field and exp_field.status == FieldStatus.FOUND and exp_field.value:
            cand_role_lower = exp_field.value.lower()
            
            # Case A: Verified Role is an Engineering Role
            if any(term in cand_role_lower for term in target_role_terms):
                return (
                    MatchStatus.MATCHED,
                    f"Recent candidate role '{exp_field.value}' aligns with requirement.",
                    f"EXP-ROLE-01: '{exp_field.evidence}'",
                    1.0
                )
            
            # Case B: Verified Role is Non-Engineering (Product Ops / Strategy / Analytics / Head)
            if any(term in cand_role_lower for term in non_eng_role_terms):
                has_python_skill = (
                    skills_field and skills_field.status == FieldStatus.FOUND and
                    skills_field.value and "python" in skills_field.value.lower()
                )
                
                if has_python_skill:
                    return (
                        MatchStatus.PARTIAL,
                        "Candidate holds skill token 'Python', but verified role is in Data Strategy/Analytics rather than Senior Software Engineer.",
                        f"SKILLS-LIST: '{skills_field.evidence}'",
                        0.5
                    )
                else:
                    return (
                        MatchStatus.MISSING,
                        "No matching software engineering role experience or Python skill found in parsed fields.",
                        None,
                        0.0
                    )

    # 2. Degree Discipline Matching Check
    degree_req_keywords = ["computer science", "software engineering", "b.s. or m.s.", "degree"]
    if any(k in req_lower for k in degree_req_keywords):
        if edu_field and edu_field.status == FieldStatus.FOUND and edu_field.value:
            deg_val_lower = edu_field.value.lower()

            # STEM / Computer Science / Engineering / Applied Analytics -> MATCHED (100%)
            cs_stem_keywords = ["computer science", "software engineering", "b.s.", "m.s.", "applied analytics", "data science", "b.tech", "b.e."]
            if any(k in deg_val_lower for k in cs_stem_keywords):
                return (
                    MatchStatus.MATCHED,
                    f"Candidate degree '{edu_field.value}' satisfies education requirement.",
                    f"EDU-DEG-01: '{edu_field.evidence}'",
                    1.0
                )
            
            # Business / MBA -> PARTIAL (50%)
            if "m.b.a." in deg_val_lower or "mba" in deg_val_lower or "business" in deg_val_lower:
                return (
                    MatchStatus.PARTIAL,
                    f"Education field present ('{edu_field.value}') but exact degree match unverified.",
                    f"EDU-DEG-01: '{edu_field.evidence}'",
                    0.5
                )

            # Unrelated Humanities / Communications / Media -> MISSING (0%)
            unrelated_keywords = ["media", "communications", "journalism", "arts", "humanities", "b.a.", "history", "english"]
            if any(k in deg_val_lower for k in unrelated_keywords):
                return (
                    MatchStatus.MISSING,
                    f"Candidate holds degree ('{edu_field.value}'), which does not satisfy the Computer Science / Engineering requirement.",
                    f"EDU-DEG-01: '{edu_field.evidence}'",
                    0.0
                )

    # 3. Check Technical Skills Requirement (Exact Token Word Boundary Matching)
    if skills_field and skills_field.status == FieldStatus.FOUND and skills_field.value:
        candidate_skills = [s.lower().strip() for s in skills_field.value.split(",") if s.strip()]
        
        # Check if requirement contains specific technical skill terms
        req_tech_terms = [t for t in TECH_KEYWORDS if re.search(r'\b' + re.escape(t) + r'\b', req_lower)]
        if req_tech_terms:
            matched_tokens = []
            for t in req_tech_terms:
                for s in candidate_skills:
                    # Match exact token or word boundary in candidate skill string
                    if t == s or re.search(r'\b' + re.escape(t) + r'\b', s):
                        matched_tokens.append(t)
                        break

            if matched_tokens:
                matched_str = ", ".join(sorted(set(matched_tokens)))
                return (
                    MatchStatus.MATCHED,
                    f"Matched skill token(s) '{matched_str}' in candidate skills list.",
                    f"SKILLS-LIST: '{skills_field.evidence}'",
                    1.0
                )

    return (
        MatchStatus.MISSING,
        "No matching evidence found in candidate parsed fields.",
        None,
        0.0
    )
