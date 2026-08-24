"""Prediction history retrieval/deletion service."""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.models.job_posting import JobPosting, Prediction
from app.schemas.job import PredictionDetail, PredictionHistoryItem, ReasonItem


def list_predictions(db: Session, limit: int = 50, offset: int = 0) -> List[PredictionHistoryItem]:
    limit = max(1, min(limit, 200))
    rows = (
        db.query(Prediction)
        .options(joinedload(Prediction.job_posting))
        .order_by(desc(Prediction.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )
    items = []
    for p in rows:
        items.append(PredictionHistoryItem(
            prediction_id=p.id,
            job_posting_id=p.job_posting_id,
            title=p.job_posting.title if p.job_posting else "",
            company=p.job_posting.company if p.job_posting else "",
            prediction=p.prediction,
            risk_score=p.risk_score,
            risk_level=p.risk_level,
            fraud_probability=p.fraud_probability,
            created_at=p.created_at,
        ))
    return items


def get_prediction_detail(db: Session, prediction_id: str) -> Optional[PredictionDetail]:
    p = (
        db.query(Prediction)
        .options(joinedload(Prediction.job_posting), joinedload(Prediction.reasons))
        .filter(Prediction.id == prediction_id)
        .first()
    )
    if not p:
        return None
    return PredictionDetail(
        prediction_id=p.id,
        prediction=p.prediction,
        fraud_probability=p.fraud_probability,
        risk_score=p.risk_score,
        risk_level=p.risk_level,
        confidence=p.confidence,
        reasons=[ReasonItem(reason=r.reason, severity=r.severity, category=r.category) for r in p.reasons],
        recommendation=p.recommendation or "",
        model_version=p.model_version,
        model_name=p.model_name,
        created_at=p.created_at,
        title=p.job_posting.title if p.job_posting else "",
        company=p.job_posting.company if p.job_posting else "",
        description=p.job_posting.description if p.job_posting else "",
    )


def delete_prediction(db: Session, prediction_id: str) -> bool:
    p = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not p:
        return False
    db.delete(p)
    db.commit()
    return True
