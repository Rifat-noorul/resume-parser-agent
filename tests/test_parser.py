"""
Unit & Integration Test Suite for Resume Parser Agent.
"""

import os
import pytest
from src.extractor import extract_text_from_file, ExtractionError
from src.segmenter import segment_resume_text, ALLOWED_SECTIONS
from src.field_parser import parse_fields, FIELD_IDS
from src.scorer import evaluate_jd_fit
from src.models import FieldStatus, MatchStatus


def test_pdf_extraction_valid():
    text = extract_text_from_file("data/resumes/sample_valid.pdf")
    assert "Alex Mercer" in text
    assert "stanford.edu" in text or "Stanford University" in text
    assert "alex.mercer@example.com" in text


def test_docx_extraction_valid():
    text = extract_text_from_file("data/resumes/sample_valid.docx")
    assert "Alex Mercer" in text
    assert "alex.mercer@example.com" in text


def test_scanned_pdf_raises_extraction_error():
    with pytest.raises(ExtractionError) as exc_info:
        extract_text_from_file("data/resumes/sample_scanned.pdf")
    assert "NO_TEXT_LAYER_DETECTED" in str(exc_info.value)


def test_segmentation_allowlist():
    raw_text = extract_text_from_file("data/resumes/sample_valid.pdf")
    sections = segment_resume_text(raw_text)

    # Check that all keys in sections are strictly within ALLOWED_SECTIONS
    for sec_name in sections.keys():
        assert sec_name in ALLOWED_SECTIONS, f"Unauthorized section category found: {sec_name}"

    assert len(sections["Header"]) > 0
    assert len(sections["Education"]) > 0
    assert len(sections["Experience"]) > 0
    assert len(sections["Skills"]) > 0


def test_field_parsing_grounding_and_sorting():
    raw_text = extract_text_from_file("data/resumes/sample_valid.pdf")
    sections = segment_resume_text(raw_text)
    fields = parse_fields(sections, raw_text)

    assert len(fields) == 10

    # Test deterministic sorting by field_id
    field_ids = [f.field_id for f in fields]
    sorted_ids = sorted(FIELD_IDS)
    assert field_ids == sorted_ids, "Fields are not deterministically sorted by field_id"

    # Check specific fields
    field_map = {f.field_id: f for f in fields}

    assert field_map["NAME-01"].status == FieldStatus.FOUND
    assert field_map["NAME-01"].value == "Alex Mercer"
    assert field_map["NAME-01"].evidence == "Alex Mercer"

    assert field_map["EMAIL-01"].status == FieldStatus.FOUND
    assert field_map["EMAIL-01"].value == "alex.mercer@example.com"

    assert field_map["PHONE-01"].status == FieldStatus.FOUND
    assert field_map["PHONE-01"].value == "+1-555-019-2834"

    assert field_map["EDU-DEG-01"].status == FieldStatus.FOUND
    assert "B.S." in field_map["EDU-DEG-01"].value

    assert field_map["EDU-YR-01"].status == FieldStatus.FOUND
    assert field_map["EDU-YR-01"].value == "2020"

    assert field_map["SKILLS-LIST"].status == FieldStatus.FOUND
    assert "Python" in field_map["SKILLS-LIST"].value


def test_scorer_zero_drift():
    raw_text = extract_text_from_file("data/resumes/sample_valid.pdf")
    sections = segment_resume_text(raw_text)
    fields = parse_fields(sections, raw_text)

    with open("data/jd/target_jd.txt", "r", encoding="utf-8") as f:
        jd_text = f.read()

    # First Run
    profile_1 = evaluate_jd_fit("data/resumes/sample_valid.pdf", fields, jd_text)
    # Second Run
    profile_2 = evaluate_jd_fit("data/resumes/sample_valid.pdf", fields, jd_text)

    # Zero-drift assertions
    assert profile_1.fit_score == profile_2.fit_score
    assert [i.requirement for i in profile_1.fit_report] == [i.requirement for i in profile_2.fit_report]
    assert [i.match_status for i in profile_1.fit_report] == [i.match_status for i in profile_2.fit_report]
