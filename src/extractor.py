"""
ReadOnly File Extractor for PDF and DOCX documents.
Strictly zero document modification, text-layer detection, and explicit Exception handling.
"""

import os
from typing import Union
import pdfplumber
import docx


class ExtractionError(Exception):
    """Custom exception raised during document extraction failures."""
    pass


def extract_text_from_file(file_path: Union[str, os.PathLike]) -> str:
    """
    Extract raw text from a PDF or DOCX file strictly in read-only mode.

    :param file_path: Path to the target document.
    :return: Full extracted raw text.
    :raises ExtractionError: If file is unsupported, unreadable, empty, or lacks a text layer.
    """
    path_str = str(file_path)
    if not os.path.exists(path_str):
        raise ExtractionError(f"FILE_NOT_FOUND: Path '{path_str}' does not exist.")

    ext = os.path.splitext(path_str)[1].lower()

    if ext == ".pdf":
        return _extract_pdf(path_str)
    elif ext == ".docx":
        return _extract_docx(path_str)
    else:
        raise ExtractionError(f"UNSUPPORTED_FORMAT: File extension '{ext}' is not supported. Use .pdf or .docx.")


def _extract_pdf(file_path: str) -> str:
    """Extract text from a PDF file using pdfplumber in read-only mode."""
    extracted_pages = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    extracted_pages.append(page_text)
    except Exception as e:
        raise ExtractionError(f"PDF_READ_FAILURE: Failed to parse PDF '{file_path}': {str(e)}") from e

    full_text = "\n".join(extracted_pages).strip()

    if not full_text:
        raise ExtractionError("NO_TEXT_LAYER_DETECTED")

    return full_text


def _extract_docx(file_path: str) -> str:
    """Extract text from a DOCX file using python-docx in read-only mode."""
    extracted_chunks = []
    try:
        doc = docx.Document(file_path)
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                extracted_chunks.append(paragraph.text.strip())

        for table in doc.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    extracted_chunks.append(" | ".join(row_cells))
    except Exception as e:
        raise ExtractionError(f"DOCX_READ_FAILURE: Failed to parse DOCX '{file_path}': {str(e)}") from e

    full_text = "\n".join(extracted_chunks).strip()

    if not full_text:
        raise ExtractionError("NO_TEXT_LAYER_DETECTED")

    return full_text
