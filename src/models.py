"""
Core Pydantic data models for the Resume Parser Agent.
"""

from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class FieldStatus(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    AMBIGUOUS = "AMBIGUOUS"


class MatchStatus(str, Enum):
    MATCHED = "MATCHED"
    MISSING = "MISSING"
    PARTIAL = "PARTIAL"


class ParsedField(BaseModel):
    field_id: str = Field(..., description="Unique field identifier, e.g., NAME-01")
    category: str = Field(..., description="Category section name, e.g., Header, Contact, Education")
    status: FieldStatus = Field(..., description="Extraction status: FOUND, NOT_FOUND, or AMBIGUOUS")
    value: Optional[str] = Field(None, description="Extracted clean value if status is FOUND")
    evidence: Optional[str] = Field(None, description="Exact raw evidence substring from document")
    source_section: Optional[str] = Field(None, description="Source section where evidence was found")
    log_reason: Optional[str] = Field(None, description="Explanation when status is NOT_FOUND or AMBIGUOUS")


class FitReportItem(BaseModel):
    requirement: str = Field(..., description="Job Description requirement statement")
    match_status: MatchStatus = Field(..., description="Match evaluation status: MATCHED, MISSING, or PARTIAL")
    explanation: str = Field(..., description="Grounding justification for the match determination")
    evidence_ref: Optional[str] = Field(None, description="Referenced field_id and matched raw evidence")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Match confidence score between 0.0 and 1.0")


class CandidateProfile(BaseModel):
    source_file: str = Field(..., description="Path to candidate resume file")
    fields: List[ParsedField] = Field(default_factory=list, description="Extracted 10 fixed candidate fields")
    fit_score: float = Field(..., ge=0.0, le=100.0, description="Overall JD fit score percentage (0-100%)")
    fit_report: List[FitReportItem] = Field(default_factory=list, description="Itemized fit evaluation report")
