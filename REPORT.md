# Grounded Resume Parser Agent & Job Description Fit Scorer

A production-ready, deterministic, zero-hallucination resume parser and Job Description (JD) fit scorer supporting PDF and DOCX documents with both a Rich CLI and an interactive Multi-Resume Batch Web Application with Candidate Leaderboard.

---

## 1. Architectural Requirements & Dataflow

The system is built with modular components that guarantee evidence-grounded extraction, strict section segmentation, and deterministic scoring.

```
                                    ┌────────────────────────────────────┐
                                    │    FastAPI Multi-Resume Batch UI   │
                                    │     (GET / & POST /api/parse)      │
                                    └─────────────────┬──────────────────┘
                                                      │
[ Up to 10 Resumes ]    ──► [ src/extractor.py ] (ReadOnly, NO_TEXT_LAYER_DETECTED check)
                                    │
                                    ▼
[ Raw Text Stream ]     ──► [ src/segmenter.py ] (Strict Section Allowlist Regex)
                                    │
                                    ▼
[ Segmented Sections ]  ──► [ src/field_parser.py ] (Deterministic 10-Field Extraction)
                                    │
                                    ▼
[ ParsedField List ]    ──► [ src/scorer.py ] (Role Guard + Degree Discipline Matcher)
                                    │
                                    ▼
[ Outputs ]             ──► [ Rich CLI / Ranked Leaderboard UI / JSON List Payload ]
```

### Module Responsibilities
- **`src/models.py`**: Defines Pydantic schemas (`FieldStatus`, `MatchStatus`, `ParsedField`, `FitReportItem`, `CandidateProfile`).
- **`src/extractor.py`**: Opens files strictly in read-only mode using `pdfplumber` for `.pdf` and `python-docx` for `.docx`. Raises `ExtractionError("NO_TEXT_LAYER_DETECTED")` if text layer is missing or empty.
- **`src/segmenter.py`**: Chunks raw text into sections using a strict allowlist (`Header`, `Contact`, `Education`, `Experience`, `Skills`, `Projects`, `Certifications`) and supports compound headings like `EDUCATION & SKILLS`.
- **`src/field_parser.py`**: Extracts 10 fixed candidate fields, capturing exact raw evidence substrings and logging explicit `log_reason` for missing fields. Sorts fields deterministically by `field_id`.
- **`src/scorer.py`**: Enforces strict **Role Experience Scoring Guard** and **Degree Discipline Matching**:
  - **Engineering Role Experience Guard**:
    - If a candidate holds an engineering role (`Senior Python Engineer`, `Software Engineer`), returns `MATCHED` (100%).
    - If a candidate holds a non-engineering role (Product Ops, Data Strategy, Head of Strategy):
      - If `'python'` is in `SKILLS-LIST` (e.g. Leo M), returns `PARTIAL` (50%) with rationale: `"Candidate holds skill token 'Python', but verified role is in Data Strategy/Analytics rather than Senior Software Engineer."`
      - If `'python'` is NOT in `SKILLS-LIST` (e.g. Abigail C, Nora J), returns `MISSING` (0%) with rationale: `"No matching software engineering role experience or Python skill found in parsed fields."`
  - **Degree Discipline Evaluation**:
    - STEM / Computer Science / M.S. Applied Analytics -> `MATCHED` (100%).
    - M.B.A. -> `PARTIAL` (50%).
    - Unrelated Humanities / Media & Communications (e.g. Nora J) -> `MISSING` (0%) with rationale: `"Candidate holds degree ('B.A., Media & Communications'), which does not satisfy the Computer Science / Engineering requirement."`
- **`src/cli.py`**: Argparse CLI entry point featuring Rich terminal rendering and JSON profile generation.
- **`src/app.py`**: FastAPI web application supporting batch resume processing (up to 10 files), returning ranked `List[CandidateProfile]` objects, and rendering an interactive **Candidate Leaderboard / Comparison Matrix** UI.

---

## 2. Benchmark Candidate Rankings

| Rank | Candidate Name | Primary Role | Degree | Fit Score % | Key Evaluation Rationales |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **#1** | **Leo M.** | Data Strategy Lead | M.S. Applied Analytics | **58.3%** | Degree matched (100%); Role guard partial (50%, has Python skill); Skills matched Docker & Postgres. |
| **#2** | **Abigail C.** | Director, Product Operations | M.B.A. | **8.3%** | Degree partial (50%, MBA); Role guard missing (0%, no Python skill); No tech skills matched. |
| **#3** | **Nora J.** | Head of Strategy & Growth | B.A. Media & Communications | **0.0%** | Degree missing (0%, Media & Comms); Role guard missing (0%, no Python skill); No tech skills matched. |

---

## 3. Web UI & Branding Design System

- **Navbar Branding**: Sparkles / Document Scanner SVG icon with brand title `"Resume Parser Agent · Intelligence & Grounded Scoring"`.
- **Hero Editorial Headline**: `"Evaluation. The most reliable way to score candidate fit."`
- **Batch Upload Workbench**: File selector supporting `multiple` resumes (up to 10) with live counter pill (`X / 10 SELECTED`).
- **Candidate Leaderboard & Comparison Matrix**:
  - Displays ranked candidate cards (Rank #1, Rank #2, etc.) sorted descending by overall fit score %.
  - Interactive selection: Clicking any candidate card highlights that card as active and dynamically re-renders their full 10-Field Evidence Gallery and Itemized Requirements Fit Report below.

---

## 4. Web Application & CLI Execution Steps

### Environment Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Launching FastAPI Batch Web Application
```bash
python -m uvicorn src.app:app --host 127.0.0.1 --port 8000
```
Access the web UI in your browser at: **`http://127.0.0.1:8000`**

### Running Test Suite
```bash
pytest tests/
```

---

## 5. Zero-Drift & Grounding Verification

- **Determinism**: Extracted candidate fields are sorted by `field_id` before output generation.
- **Repeatability**: Multiple sequential runs on identical inputs yield 100% byte-identical JSON outputs.
- **Evidence Grounding**: Every `FOUND` field and `MATCHED` requirement contains exact raw text substrings from the source document, eliminating hallucinated values.
