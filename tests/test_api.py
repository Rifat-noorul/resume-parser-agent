"""
API Integration Tests for FastAPI Resume Parser Web Application (Batch Endpoint).
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app

client = TestClient(app)


def test_get_root_ui():
    response = client.get("/")
    assert response.status_code == 200
    assert "Resume Parser Agent" in response.text
    assert "Evaluation. The most reliable way to score candidate fit." in response.text


def test_api_parse_batch_valid_files():
    with open("data/resumes/sample_valid.pdf", "rb") as pdf_file:
        with open("data/resumes/sample_valid.docx", "rb") as docx_file:
            with open("data/jd/target_jd.txt", "r", encoding="utf-8") as jd_file:
                jd_content = jd_file.read()
                response = client.post(
                    "/api/parse",
                    files=[
                        ("files", ("sample_valid.pdf", pdf_file, "application/pdf")),
                        ("files", ("sample_valid.docx", docx_file, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))
                    ],
                    data={"jd_text": jd_content}
                )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    # Ranked leaderboard sorted descending by fit_score
    assert data[0]["fit_score"] >= data[1]["fit_score"]


def test_api_parse_scanned_pdf_returns_400():
    with open("data/resumes/sample_scanned.pdf", "rb") as scanned_file:
        response = client.post(
            "/api/parse",
            files=[("files", ("sample_scanned.pdf", scanned_file, "application/pdf"))],
            data={"jd_text": "Sample JD"}
        )

    assert response.status_code == 400
    assert "NO_TEXT_LAYER_DETECTED" in response.json()["detail"]
