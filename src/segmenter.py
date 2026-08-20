"""
Resume text segmenter into strict allowlist section categories.
Guarantees zero creation of dynamic or non-allowlisted section titles.
"""

import re
from typing import Dict, List, Set

# Strict allowlist of permitted section categories
ALLOWED_SECTIONS: List[str] = [
    "Header",
    "Contact",
    "Education",
    "Experience",
    "Skills",
    "Projects",
    "Certifications"
]

# Section regex patterns mapping to allowlist categories (supports compound headers)
SECTION_HEADER_PATTERNS: Dict[str, re.Pattern] = {
    "Contact": re.compile(
        r'^(?:contact|contact\s+info(?:rmation)?|personal\s+details|personal\s+info|get\s+in\s+touch)$',
        re.IGNORECASE
    ),
    "Education": re.compile(
        r'^(?:education|academic\s+background|academic\s+qualifications|qualifications|academic\s+profile|education\s*(?:&|and|\/)\s*skills)$',
        re.IGNORECASE
    ),
    "Experience": re.compile(
        r'^(?:experience|work\s+experience|employment\s+history|professional\s+experience|work\s+history|career\s+history|selected\s+impact)$',
        re.IGNORECASE
    ),
    "Skills": re.compile(
        r'^(?:skills|technical\s+skills|core\s+competencies|technologies|proficiencies|areas\s+of\s+expertise|skill\s+set|education\s*(?:&|and|\/)\s*skills)$',
        re.IGNORECASE
    ),
    "Projects": re.compile(
        r'^(?:projects|key\s+projects|personal\s+projects|academic\s+projects|technical\s+projects|projects\s*(?:&|and|\/)\s*certifications)$',
        re.IGNORECASE
    ),
    "Certifications": re.compile(
        r'^(?:certifications|certificates|licenses|accreditations|certifications\s+&\s+licenses|projects\s*(?:&|and|\/)\s*certifications)$',
        re.IGNORECASE
    ),
}


def segment_resume_text(raw_text: str) -> Dict[str, str]:
    """
    Segment raw document text into strict allowlisted section categories.

    :param raw_text: Raw extracted document text.
    :return: Dictionary mapping section names (strictly from ALLOWED_SECTIONS) to text.
    """
    sections: Dict[str, List[str]] = {sec: [] for sec in ALLOWED_SECTIONS}
    current_sections: Set[str] = {"Header"}

    lines = raw_text.splitlines()

    for line in lines:
        stripped_line = line.strip()
        if not stripped_line:
            continue

        # Clean decorative symbols (#, *, -, :, =, _) for header checking
        clean_candidate = re.sub(r'^[\*\-\#\=\_\:\s]+|[\*\-\#\=\_\:\s]+$', '', stripped_line).strip()

        # Check for section match only if line is short enough to be a heading (< 60 chars)
        matched_sections: Set[str] = set()
        if len(clean_candidate) < 60:
            for sec_name, pattern in SECTION_HEADER_PATTERNS.items():
                if pattern.match(clean_candidate) or pattern.match(stripped_line):
                    matched_sections.add(sec_name)

        if matched_sections:
            current_sections = matched_sections
        else:
            # Distribute body line to all active section buffers (supports compound headers)
            for sec in current_sections:
                sections[sec].append(stripped_line)

    # Return clean, joined text blocks strictly adhering to allowlisted categories
    return {sec: "\n".join(content_lines).strip() for sec, content_lines in sections.items()}