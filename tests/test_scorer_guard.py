"""
Unit tests for Role Experience Scoring Guard & Degree Discipline Matching in src/scorer.py.
"""

import pytest
from src.extractor import extract_text_from_file
from src.segmenter import segment_resume_text
from src.field_parser import parse_fields
from src.scorer import evaluate_jd_fit
from src.models import MatchStatus


def test_scorer_leo_m_ranking():
    # Leo M: M.S. Applied Analytics, Data Strategy Lead, HAS Python skill
    resume_path = "data/resumes/Leo_M_Resume.docx"
    raw_text = extract_text_from_file(resume_path)
    sections = segment_resume_text(raw_text)
    fields = parse_fields(sections, raw_text)

    with open("data/jd/target_jd.txt", "r", encoding="utf-8") as f:
        jd_text = f.read()

    profile = evaluate_jd_fit(resume_path, fields, jd_text)
    
    # Verify score is in ~50.0% - 58.3% range (or 58.3%)
    assert 50.0 <= profile.fit_score <= 60.0
    
    # Check degree matched
    deg_item = next(i for i in profile.fit_report if "degree" in i.requirement.lower())
    assert deg_item.match_status == MatchStatus.MATCHED

    # Check role experience partial (has Python in skills, but role is Data Strategy Lead)
    role_item = next(i for i in profile.fit_report if "experience as" in i.requirement.lower())
    assert role_item.match_status == MatchStatus.PARTIAL
    assert "Candidate holds skill token 'Python', but verified role is in Data Strategy/Analytics" in role_item.explanation


def test_scorer_abigail_c_ranking():
    # Abigail C: M.B.A., Director Product Operations, NO Python skill
    resume_path = "data/resumes/Abigail_C_Fictional_Resume.docx"
    raw_text = extract_text_from_file(resume_path)
    sections = segment_resume_text(raw_text)
    fields = parse_fields(sections, raw_text)

    with open("data/jd/target_jd.txt", "r", encoding="utf-8") as f:
        jd_text = f.read()

    profile = evaluate_jd_fit(resume_path, fields, jd_text)
    
    # Verify score is ~8.3%
    assert profile.fit_score <= 10.0

    # Check degree partial (M.B.A.)
    deg_item = next(i for i in profile.fit_report if "degree" in i.requirement.lower())
    assert deg_item.match_status == MatchStatus.PARTIAL

    # Check role experience missing (NO Python skill found)
    role_item = next(i for i in profile.fit_report if "experience as" in i.requirement.lower())
    assert role_item.match_status == MatchStatus.MISSING
    assert "No matching software engineering role experience or Python skill found" in role_item.explanation


def test_scorer_nora_j_ranking():
    # Nora J: B.A. Media & Communications, Head of Strategy & Growth, NO tech skills
    resume_path = "data/resumes/Nora_J_Resume.docx"
    raw_text = extract_text_from_file(resume_path)
    sections = segment_resume_text(raw_text)
    fields = parse_fields(sections, raw_text)

    with open("data/jd/target_jd.txt", "r", encoding="utf-8") as f:
        jd_text = f.read()

    profile = evaluate_jd_fit(resume_path, fields, jd_text)
    
    # Verify score is 0.0%
    assert profile.fit_score == 0.0

    # Check degree missing (B.A. Media & Communications)
    deg_item = next(i for i in profile.fit_report if "degree" in i.requirement.lower())
    assert deg_item.match_status == MatchStatus.MISSING
    assert "does not satisfy the Computer Science / Engineering requirement" in deg_item.explanation
