import os
from docx import Document

os.makedirs("data/resumes", exist_ok=True)

docx_path = "data/resumes/Abigail_C_Fictional_Resume.docx"
doc = Document()

lines = [
    "Abigail C.",
    "Email: abigail.c@example.com | Phone: +1-555-019-3821",
    "Location: San Francisco, CA | LinkedIn: linkedin.com/in/abigailc",
    "",
    "EDUCATION & SKILLS",
    "M.B.A. - Stanford Graduate School of Business (2021)",
    "Product strategy · Operating cadence · Go-to-market · Customer research · OKRs · SQL · Tableau · Notion · Jira · Facilitation",
    "",
    "EXPERIENCE",
    "Senior Product Manager - TechVentures Inc.",
    "- Led cross-functional teams building enterprise SaaS products.",
    "",
    "PROJECTS & CERTIFICATIONS",
    "Certified Scrum Product Owner (CSPO) | SaaS Growth Playbook"
]

for l in lines:
    doc.add_paragraph(l)

doc.save(docx_path)
print(f"Created {docx_path}")
