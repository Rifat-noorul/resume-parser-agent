import os
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

os.makedirs("data/resumes", exist_ok=True)

# 1. Create sample_valid.pdf
pdf_path = "data/resumes/sample_valid.pdf"
c = canvas.Canvas(pdf_path, pagesize=letter)
text_object = c.beginText(50, 750)
text_object.setFont("Helvetica", 11)

resume_text_lines = [
    "Alex Mercer",
    "Email: alex.mercer@example.com | Phone: +1-555-019-2834",
    "Location: San Francisco, CA | LinkedIn: linkedin.com/in/alexmercer-dev",
    "",
    "Education",
    "B.S. in Computer Science - Stanford University (2020)",
    "",
    "Experience",
    "Senior Python Engineer - CloudScale Solutions",
    "- Led development of microservices using Python, FastAPI, and Pydantic.",
    "- Designed scalable PostgreSQL database architecture and Docker containers on AWS.",
    "",
    "Skills",
    "Python, FastAPI, Pydantic, PostgreSQL, Docker, AWS, REST APIs, Git, Pytest",
    "",
    "Projects & Certifications",
    "AWS Certified Solutions Architect | Distributed Task Queue Engine"
]

for line in resume_text_lines:
    text_object.textLine(line)

c.drawText(text_object)
c.save()
print(f"Created {pdf_path}")

# 2. Create sample_valid.docx
docx_path = "data/resumes/sample_valid.docx"
doc = Document()
for line in resume_text_lines:
    doc.add_paragraph(line)
doc.save(docx_path)
print(f"Created {docx_path}")

# 3. Create sample_scanned.pdf (Empty page without text layer)
scanned_pdf_path = "data/resumes/sample_scanned.pdf"
c_scanned = canvas.Canvas(scanned_pdf_path, pagesize=letter)
# Save blank page with no text layer drawn
c_scanned.showPage()
c_scanned.save()
print(f"Created {scanned_pdf_path}")
