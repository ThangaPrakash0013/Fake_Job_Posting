"""
Analysis service — orchestrates the real-time prediction pipeline:

    Raw request -> validation -> feature extraction -> ML inference
    -> risk scoring -> explanation generation -> DB persistence -> response
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.ml.explainability import build_reasons
from app.ml.inference import get_engine
from app.ml.risk_engine import compute_risk
from app.ml.text_features import JobPostingInput
from app.models.job_posting import JobPosting, Prediction, PredictionReason
from app.schemas.job import AnalyzeResponse, JobPostingRequest, ReasonItem

logger = logging.getLogger(__name__)


class EmptyPostingError(ValueError):
    pass


def _request_to_job_input(req: JobPostingRequest) -> JobPostingInput:
    req = req.normalized()
    return JobPostingInput(
        title=req.title,
        company_profile="",  # company *name* (req.company) is metadata, not the profile blurb
        description=req.description,
        requirements=req.requirements,
        benefits=req.benefits,
        location=req.location,
        department=req.department,
        salary_range=req.salary_range,
        employment_type=req.employment_type,
        required_experience=req.required_experience,
        required_education=req.required_education,
        industry=req.industry,
        function=req.function,
        telecommuting=int(req.telecommuting),
        has_company_logo=int(req.has_company_logo),
        has_questions=int(req.has_questions),
        contact_email=req.contact_email,
    )


def analyze_job_posting(req: JobPostingRequest, db: Session) -> AnalyzeResponse:
    req = req.normalized()
    if not req.has_content():
        raise EmptyPostingError("Job posting is empty — provide at least a title or description.")

    job_input = _request_to_job_input(req)
    engine = get_engine()

    result = engine.predict(job_input)
    risk = compute_risk(result.fraud_probability, result.signal_features)
    reasons = build_reasons(
        fraud_probability=result.fraud_probability,
        signal_features=result.signal_features,
        contribution_vector=result.contribution_vector,
        all_feature_names=result.all_feature_names,
    )

    # --- Persist ---
    job_posting = JobPosting(
        title=req.title[:500] or "(untitled posting)",
        company=req.company[:500],
        description=req.description,
        requirements=req.requirements,
        benefits=req.benefits,
        location=req.location[:300],
        employment_type=req.employment_type[:100],
        salary_range=req.salary_range[:200],
        source_url="",
    )
    db.add(job_posting)
    db.flush()  # get job_posting.id without committing yet

    prediction = Prediction(
        job_posting_id=job_posting.id,
        prediction=risk.prediction,
        fraud_probability=result.fraud_probability,
        risk_score=risk.risk_score,
        risk_level=risk.risk_level,
        confidence=risk.confidence,
        recommendation=risk.recommendation,
        model_version=result.model_version,
        model_name=result.model_name,
    )
    db.add(prediction)
    db.flush()

    for r in reasons:
        db.add(PredictionReason(
            prediction_id=prediction.id, reason=r.reason, severity=r.severity, category=r.category,
        ))

    db.commit()
    db.refresh(prediction)

    logger.info(
        "Analyzed posting id=%s risk_score=%d risk_level=%s prob=%.4f",
        job_posting.id, risk.risk_score, risk.risk_level, result.fraud_probability,
    )

    return AnalyzeResponse(
        prediction_id=prediction.id,
        prediction=risk.prediction,
        fraud_probability=round(result.fraud_probability, 4),
        risk_score=risk.risk_score,
        risk_level=risk.risk_level,
        confidence=risk.confidence,
        reasons=[ReasonItem(reason=r.reason, severity=r.severity, category=r.category) for r in reasons],
        recommendation=risk.recommendation,
        model_version=result.model_version,
        model_name=result.model_name,
        created_at=prediction.created_at,
    )
