"""
Pydantic schemas — request/response contracts for the API.
All incoming data is validated here (field length limits, types) before it
ever reaches the ML pipeline or database.
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

MAX_LEN = 20000
MAX_SHORT_LEN = 500


class JobPostingRequest(BaseModel):
    """Request body for POST /api/analyze — paste-based analysis."""

    title: str = Field(default="", max_length=MAX_SHORT_LEN)
    company: str = Field(default="", max_length=MAX_SHORT_LEN)
    description: str = Field(default="", max_length=MAX_LEN)
    requirements: str = Field(default="", max_length=MAX_LEN)
    benefits: str = Field(default="", max_length=MAX_LEN)
    location: str = Field(default="", max_length=MAX_SHORT_LEN)
    department: str = Field(default="", max_length=MAX_SHORT_LEN)
    salary_range: str = Field(default="", max_length=200)
    employment_type: str = Field(default="", max_length=100)
    required_experience: str = Field(default="", max_length=200)
    required_education: str = Field(default="", max_length=200)
    industry: str = Field(default="", max_length=200)
    function: str = Field(default="", max_length=200)
    contact_email: str = Field(default="", max_length=254)

    telecommuting: bool = False
    has_company_logo: bool = False
    has_questions: bool = False

    # "Paste full posting" convenience mode: if raw_text is provided and
    # description is empty, raw_text is used as the description.
    raw_text: Optional[str] = Field(default=None, max_length=MAX_LEN)

    @field_validator("*", mode="before")
    @classmethod
    def strip_none(cls, v):
        return "" if v is None else v

    def normalized(self) -> "JobPostingRequest":
        """If the user pasted a full posting into raw_text and left the
        structured fields empty, treat raw_text as the description."""
        if self.raw_text and not self.description.strip():
            self.description = self.raw_text
        return self

    def has_content(self) -> bool:
        return bool(
            self.title.strip() or self.description.strip() or self.requirements.strip()
            or (self.raw_text or "").strip()
        )


class URLAnalysisRequest(BaseModel):
    url: str = Field(..., max_length=2000)


class ReasonItem(BaseModel):
    reason: str
    severity: str  # info | warning | critical | positive
    category: Optional[str] = None


class AnalyzeResponse(BaseModel):
    prediction_id: str
    prediction: str
    fraud_probability: float
    risk_score: int
    risk_level: str
    confidence: float
    reasons: List[ReasonItem]
    recommendation: str
    model_version: str
    model_name: str
    created_at: datetime
    disclaimer: str = (
        "This is an automated AI risk assessment, not a guaranteed determination "
        "of fraud. Use it as one signal alongside your own judgement."
    )


class PredictionHistoryItem(BaseModel):
    prediction_id: str
    job_posting_id: str
    title: str
    company: str
    prediction: str
    risk_score: int
    risk_level: str
    fraud_probability: float
    created_at: datetime

    model_config = {"from_attributes": True}


class PredictionDetail(AnalyzeResponse):
    title: str
    company: str
    description: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    database: str


class ErrorResponse(BaseModel):
    detail: str
