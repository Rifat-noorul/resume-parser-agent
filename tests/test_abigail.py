"""
Test parsing Abigail's resume with compound EDUCATION & SKILLS heading.
"""

import pytest
from src.extractor import extract_text_from_file
from src.segmenter import segment_resume_text
from src.field_parser import parse_fields
from src.models import FieldStatus


def test_abigail_resume_skills_parsing():
    resume_path = "data/resumes/Abigail_C_Fictional_Resume.docx"
    raw_text = extract_text_from_file(resume_path)
    sections = segment_resume_text(raw_text)

    # Verify compound section routing
    assert len(sections["Education"]) > 0
    assert len(sections["Skills"]) > 0

    # Parse 10 fields seamlessly with 1 or 2 arguments
    fields_1 = parse_fields(sections, raw_text)
    fields_2 = parse_fields(sections)
    assert fields_1 == fields_2

    field_map = {f.field_id: f for f in fields_1}

    # Verify SKILLS-LIST status, value, and evidence
    skills_field = field_map["SKILLS-LIST"]
    assert skills_field.status == FieldStatus.FOUND
    assert "Product strategy" in skills_field.value
    assert "SQL" in skills_field.value
    assert "Facilitation" in skills_field.value
    assert skills_field.evidence == "Product strategy · Operating cadence · Go-to-market · Customer research · OKRs · SQL · Tableau · Notion · Jira · Facilitation"
