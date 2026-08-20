"""
Deterministic 10-Field Parser for Resume Documents.
Captures exact raw document evidence substrings and maintains zero hallucination.
"""

import re
from typing import Dict, List, Optional
from src.models import ParsedField, FieldStatus

# 10 Fixed Field IDs
FIELD_IDS = [
    "NAME-01",
    "EMAIL-01",
    "PHONE-01",
    "URL-01",
    "LOC-01",
    "EDU-DEG-01",
    "EDU-YR-01",
    "EXP-ROLE-01",
    "SKILLS-LIST",
    "PROJ-CERT-01",
]


def parse_fields(sections: Dict[str, str], raw_text: str = "") -> List[ParsedField]:
    """
    Parse exactly 10 fixed candidate fields from segmented resume sections and raw text.

    :param sections: Dictionary of segmented resume sections.
    :param raw_text: Full raw text of the document (optional fallback).
    :return: Deterministically sorted list of ParsedField objects.
    """
    if not raw_text:
        raw_text = "\n".join(sections.values())

    fields: List[ParsedField] = []

    # 1. NAME-01
    fields.append(_parse_name(sections.get("Header", ""), raw_text))

    # 2. EMAIL-01
    fields.append(_parse_email(sections.get("Contact", ""), raw_text))

    # 3. PHONE-01
    fields.append(_parse_phone(sections.get("Contact", ""), raw_text))

    # 4. URL-01
    fields.append(_parse_url(sections.get("Contact", ""), raw_text))

    # 5. LOC-01
    fields.append(_parse_location(sections.get("Contact", ""), raw_text))

    # 6. EDU-DEG-01
    fields.append(_parse_edu_degree(sections.get("Education", ""), raw_text))

    # 7. EDU-YR-01
    fields.append(_parse_edu_year(sections.get("Education", ""), raw_text))

    # 8. EXP-ROLE-01
    fields.append(_parse_exp_role(sections.get("Experience", ""), raw_text))

    # 9. SKILLS-LIST
    fields.append(_parse_skills(sections.get("Skills", ""), raw_text))

    # 10. PROJ-CERT-01
    fields.append(_parse_proj_cert(sections.get("Projects", ""), sections.get("Certifications", ""), raw_text))

    # Sort deterministically by field_id before returning
    fields.sort(key=lambda f: f.field_id)
    return fields


def _parse_name(header_text: str, raw_text: str = "") -> ParsedField:
    search_text = header_text if header_text.strip() else raw_text
    lines = [line.strip() for line in search_text.splitlines() if line.strip()]

    invalid_words = [
        "resume", "curriculum", "vitae", "cv", "page", "contact", "email", "phone",
        "education", "experience", "skills", "projects", "certifications", "profile", 
        "summary", "fictional", "sample", "leader", "manager", "engineer", "developer"
    ]

    for line in lines[:6]:
        line_clean = re.sub(r'^[#*\-_\s]+|[#*\-_\s]+$', '', line).strip()
        line_lower = line_clean.lower()

        if any(char == '@' for char in line_clean):
            continue
        if "linkedin.com" in line_lower or "github.com" in line_lower or "http" in line_lower:
            continue
        if len(re.findall(r'\d', line_clean)) >= 4:
            continue
        if any(w in line_lower for w in invalid_words):
            continue
        if re.match(r'^[A-Za-z\.\s\-\']+$', line_clean) and 1 <= len(line_clean.split()) <= 5:
            return ParsedField(
                field_id="NAME-01",
                category="Header",
                status=FieldStatus.FOUND,
                value=line_clean,
                evidence=line_clean,
                source_section="Header"
            )

    return ParsedField(
        field_id="NAME-01",
        category="Header",
        status=FieldStatus.NOT_FOUND,
        log_reason="No candidate name detected in top header lines."
    )


def _parse_email(contact_text: str, raw_text: str = "") -> ParsedField:
    search_text = contact_text + "\n" + raw_text
    match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', search_text)

    if match:
        raw_match = match.group(0).strip()
        source = "Contact" if contact_text.strip() and match.start() < len(contact_text) else "FullText"
        return ParsedField(
            field_id="EMAIL-01",
            category="Contact",
            status=FieldStatus.FOUND,
            value=raw_match,
            evidence=raw_match,
            source_section=source
        )

    return ParsedField(
        field_id="EMAIL-01",
        category="Contact",
        status=FieldStatus.NOT_FOUND,
        log_reason="No valid RFC email pattern found in Contact section or document text."
    )


def _parse_phone(contact_text: str, raw_text: str = "") -> ParsedField:
    search_text = contact_text + "\n" + raw_text
    phone_pattern = re.compile(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b')
    match = phone_pattern.search(search_text)

    if match:
        raw_match = match.group(0).strip()
        source = "Contact" if contact_text.strip() and match.start() < len(contact_text) else "FullText"
        return ParsedField(
            field_id="PHONE-01",
            category="Contact",
            status=FieldStatus.FOUND,
            value=raw_match,
            evidence=raw_match,
            source_section=source
        )

    return ParsedField(
        field_id="PHONE-01",
        category="Contact",
        status=FieldStatus.NOT_FOUND,
        log_reason="No ITU/NANP 10-digit phone number pattern detected."
    )


def _parse_url(contact_text: str, raw_text: str = "") -> ParsedField:
    search_text = contact_text + "\n" + raw_text
    url_pattern = re.compile(
        r'(?:https?://)?(?:www\.)?(?:linkedin\.com/(?:in/)?[a-zA-Z0-9_\-]+|github\.com/[a-zA-Z0-9_\-]+)',
        re.IGNORECASE
    )
    match = url_pattern.search(search_text)

    if match:
        raw_match = match.group(0).strip()
        source = "Contact" if contact_text.strip() and match.start() < len(contact_text) else "FullText"
        return ParsedField(
            field_id="URL-01",
            category="Contact",
            status=FieldStatus.FOUND,
            value=raw_match,
            evidence=raw_match,
            source_section=source
        )

    return ParsedField(
        field_id="URL-01",
        category="Contact",
        status=FieldStatus.NOT_FOUND,
        log_reason="No LinkedIn or GitHub URL pattern detected."
    )


def _parse_location(contact_text: str, raw_text: str = "") -> ParsedField:
    search_text = contact_text if contact_text.strip() else raw_text
    loc_pattern = re.compile(
        r'\b[A-Z][a-zA-Z\s]{1,20},\s*(?:[A-Z]{2}|[A-Z][a-zA-Z\s]{1,20})\b'
    )
    match = loc_pattern.search(search_text)

    if match:
        raw_match = match.group(0).strip()
        source = "Contact" if contact_text.strip() else "FullText"
        return ParsedField(
            field_id="LOC-01",
            category="Contact",
            status=FieldStatus.FOUND,
            value=raw_match,
            evidence=raw_match,
            source_section=source
        )

    return ParsedField(
        field_id="LOC-01",
        category="Contact",
        status=FieldStatus.NOT_FOUND,
        log_reason="No City, State/Country location pattern detected."
    )


def _parse_edu_degree(edu_text: str, raw_text: str = "") -> ParsedField:
    search_text = edu_text if edu_text.strip() else raw_text
    degree_pattern = re.compile(
        r'\b(?:B\.?E\.?|B\.?Tech\.?|B\.?S\.?|B\.?A\.?|M\.?S\.?|M\.?Tech\.?|M\.?B\.?A\.?|Ph\.?D\.?|'
        r'Bachelor(?:s)?(?:\s+of\s+[A-Za-z\s]+)?|Master(?:s)?(?:\s+of\s+[A-Za-z\s]+)?|'
        r'Associate(?:\s+of\s+[A-Za-z\s]+)?|Degree)\b',
        re.IGNORECASE
    )

    for line in search_text.splitlines():
        match = degree_pattern.search(line)
        if match:
            line_str = line.strip()
            source = "Education" if edu_text.strip() else "FullText"
            return ParsedField(
                field_id="EDU-DEG-01",
                category="Education",
                status=FieldStatus.FOUND,
                value=line_str,
                evidence=line_str,
                source_section=source
            )

    return ParsedField(
        field_id="EDU-DEG-01",
        category="Education",
        status=FieldStatus.NOT_FOUND,
        log_reason="No degree keyword (B.E./B.Tech/BS/MS/Degree) detected in Education section."
    )


def _parse_edu_year(edu_text: str, raw_text: str = "") -> ParsedField:
    if edu_text.strip():
        year_pattern = re.compile(r'\b(19\d\d|20\d\d)\b')
        matches = year_pattern.findall(edu_text)
        if matches:
            grad_year = matches[-1]
            return ParsedField(
                field_id="EDU-YR-01",
                category="Education",
                status=FieldStatus.FOUND,
                value=grad_year,
                evidence=grad_year,
                source_section="Education"
            )

    return ParsedField(
        field_id="EDU-YR-01",
        category="Education",
        status=FieldStatus.NOT_FOUND,
        log_reason="No 4-digit graduation year detected in Education section."
    )


def _parse_exp_role(exp_text: str, raw_text: str = "") -> ParsedField:
    search_text = exp_text.strip()
    if search_text:
        lines = [line.strip() for line in search_text.splitlines() if line.strip()]
        if lines:
            top_line = lines[0]
            return ParsedField(
                field_id="EXP-ROLE-01",
                category="Experience",
                status=FieldStatus.FOUND,
                value=top_line,
                evidence=top_line,
                source_section="Experience"
            )

    return ParsedField(
        field_id="EXP-ROLE-01",
        category="Experience",
        status=FieldStatus.NOT_FOUND,
        log_reason="No job role or experience entry detected in Experience section."
    )


def _parse_skills(skills_text: str, raw_text: str = "") -> ParsedField:
    target_text = skills_text.strip()
    
    if not target_text:
        return ParsedField(
            field_id="SKILLS-LIST",
            category="Skills",
            status=FieldStatus.NOT_FOUND,
            log_reason="No skills list or tokens detected in Skills section."
        )

    # Find candidate lines (excluding degree lines if Education & Skills are combined)
    lines = [l.strip() for l in target_text.splitlines() if l.strip()]
    skill_lines = []
    for l in lines:
        if not re.search(r'\b(?:M\.?B\.?A\.?|B\.?Tech\.?|B\.?E\.?|B\.?S\.?|M\.?S\.?|Ph\.?D\.?|Bachelor|Master|Degree)\b', l, re.IGNORECASE):
            skill_lines.append(l)
    
    parse_source = "\n".join(skill_lines) if skill_lines else target_text
    
    # Split tokens using middle dots (·), bullets (•), pipes, commas, semicolons, tabs, newlines, asterisks
    raw_tokens = re.split(r'[\·\•\|\,\n\;\t\/\*]+|(?<=\s)\-(?=\s)', parse_source)
    
    cleaned_skills = []
    stopwords = {"and", "&", "the", "with", "in", "of", "to", "skills", "tools", "proficiencies"}
    
    for token in raw_tokens:
        tok = token.strip()
        if tok and 2 <= len(tok) <= 35 and not tok.isdigit():
            if tok.lower() not in stopwords:
                cleaned_skills.append(tok)

    if cleaned_skills:
        value_str = ", ".join(cleaned_skills)
        evidence_str = skill_lines[-1] if skill_lines else lines[-1]
        return ParsedField(
            field_id="SKILLS-LIST",
            category="Skills",
            status=FieldStatus.FOUND,
            value=value_str,
            evidence=evidence_str,
            source_section="Skills"
        )

    return ParsedField(
        field_id="SKILLS-LIST",
        category="Skills",
        status=FieldStatus.NOT_FOUND,
        log_reason="No skills list or tokens detected in Skills section."
    )


def _parse_proj_cert(proj_text: str, cert_text: str, raw_text: str = "") -> ParsedField:
    if proj_text.strip():
        lines = [line.strip() for line in proj_text.splitlines() if line.strip()]
        if lines:
            return ParsedField(
                field_id="PROJ-CERT-01",
                category="Projects",
                status=FieldStatus.FOUND,
                value=lines[0],
                evidence=lines[0],
                source_section="Projects"
            )

    if cert_text.strip():
        lines = [line.strip() for line in cert_text.splitlines() if line.strip()]
        if lines:
            return ParsedField(
                field_id="PROJ-CERT-01",
                category="Certifications",
                status=FieldStatus.FOUND,
                value=lines[0],
                evidence=lines[0],
                source_section="Certifications"
            )

    return ParsedField(
        field_id="PROJ-CERT-01",
        category="Projects",
        status=FieldStatus.NOT_FOUND,
        log_reason="No projects or certifications detected in Projects or Certifications section."
    )