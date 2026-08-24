"""
ORM models.

    job_postings         — the raw submitted posting content
    predictions          — one prediction result per analyzed posting
    prediction_reasons   — individual explanation bullets tied to a prediction
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, DateTime, Float, ForeignKey, Integer, String, Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobPosting(Base):
    __tablename__ = "job_postings"

    id = Column(String(36), primary_key=True, default=_uuid)
    title = Column(String(500), nullable=False, default="")
    company = Column(String(500), nullable=True, default="")
    description = Column(Text, nullable=False, default="")
    requirements = Column(Text, nullable=True, default="")
    benefits = Column(Text, nullable=True, default="")
    location = Column(String(300), nullable=True, default="")
    employment_type = Column(String(100), nullable=True, default="")
    salary_range = Column(String(200), nullable=True, default="")
    source_url = Column(String(2000), nullable=True, default="")
    created_at = Column(DateTime(timezone=True), default=_utcnow, index=True)

    predictions = relationship("Prediction", back_populates="job_posting",
                                cascade="all, delete-orphan")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(String(36), primary_key=True, default=_uuid)
    job_posting_id = Column(String(36), ForeignKey("job_postings.id", ondelete="CASCADE"),
                             nullable=False, index=True)

    prediction = Column(String(50), nullable=False)          # "Legitimate" | "Suspicious" | "Likely Fraudulent"
    fraud_probability = Column(Float, nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(20), nullable=False)           # LOW | MEDIUM | HIGH | CRITICAL
    confidence = Column(Float, nullable=False)
    recommendation = Column(Text, nullable=True)

    model_version = Column(String(100), nullable=False)
    model_name = Column(String(100), nullable=False)

    created_at = Column(DateTime(timezone=True), default=_utcnow, index=True)

    job_posting = relationship("JobPosting", back_populates="predictions")
    reasons = relationship("PredictionReason", back_populates="prediction",
                            cascade="all, delete-orphan")


class PredictionReason(Base):
    __tablename__ = "prediction_reasons"

    id = Column(String(36), primary_key=True, default=_uuid)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"),
                            nullable=False, index=True)
    reason = Column(String(500), nullable=False)
    severity = Column(String(20), nullable=False, default="info")  # info | warning | critical | positive
    category = Column(String(50), nullable=True)  # e.g. "payment", "salary", "urgency", "ml_signal"

    prediction = relationship("Prediction", back_populates="reasons")
