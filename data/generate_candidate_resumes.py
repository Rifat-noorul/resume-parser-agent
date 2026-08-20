import os
from docx import Document

os.makedirs("data/resumes", exist_ok=True)

# 1. Create Leo_M_Resume.docx
doc_leo = Document()
leo_lines = [
    "Leo M.",
    "Email: leo.m@example.com | Phone: +1-555-019-8821 | Location: New York, NY",
    "",
    "EDUCATION",
    "M.S. in Applied Analytics - Columbia University (2022)",
    "",
    "EXPERIENCE",
    "Data Strategy & Operations Lead - AnalyticsCorp",
    "- Directed data strategy, infrastructure, and analytics operations.",
    "",
    "SKILLS",
    "Python, SQL, Tableau, Docker, Data Pipeline, PostgreSQL"
]
for line in leo_lines:
    doc_leo.add_paragraph(line)
doc_leo.save("data/resumes/Leo_M_Resume.docx")
print("Created data/resumes/Leo_M_Resume.docx")

# 2. Create Nora_J_Resume.docx
doc_nora = Document()
nora_lines = [
    "Nora J.",
    "Email: nora.j@example.com | Phone: +1-555-019-9943 | Location: Los Angeles, CA",
    "",
    "EDUCATION",
    "B.A., Media & Communications - UCLA (2019)",
    "",
    "EXPERIENCE",
    "Head of Strategy & Growth - MediaBrand",
    "- Led brand growth strategy, communications, and public relations.",
    "",
    "SKILLS",
    "Content strategy, Brand storytelling, Public Relations, Growth Marketing"
]
for line in nora_lines:
    doc_nora.add_paragraph(line)
doc_nora.save("data/resumes/Nora_J_Resume.docx")
print("Created data/resumes/Nora_J_Resume.docx")
