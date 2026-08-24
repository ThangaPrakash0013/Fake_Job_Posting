"""API route definitions."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.ml.inference import ModelNotLoadedError, get_engine
from app.schemas.job import (
    AnalyzeResponse, HealthResponse, JobPostingRequest, PredictionDetail,
    PredictionHistoryItem, URLAnalysisRequest,
)
from app.services.analysis_service import EmptyPostingError, analyze_job_posting
from app.services.history_service import delete_prediction, get_prediction_detail, list_predictions
from app.services.url_fetch_service import URLFetchError, fetch_job_posting_text

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health(db: Session = Depends(get_db)):
    model_loaded = False
    model_name = None
    model_version = None
    try:
        engine = get_engine()
        model_loaded = engine.loaded
        model_name = engine.model_meta.get("selected_model")
        model_version = engine.model_meta.get("model_version")
    except ModelNotLoadedError:
        pass

    db_status = "connected"
    try:
        db.execute(sql_text("SELECT 1"))
    except Exception as e:  # pragma: no cover
        logger.error("Database health check failed: %s", e)
        db_status = "unavailable"

    return HealthResponse(
        status="ok" if model_loaded and db_status == "connected" else "degraded",
        model_loaded=model_loaded,
        model_name=model_name,
        model_version=model_version,
        database=db_status,
    )


@router.post("/analyze", response_model=AnalyzeResponse, tags=["analysis"])
def analyze(payload: JobPostingRequest, db: Session = Depends(get_db)):
    try:
        return analyze_job_posting(payload, db)
    except EmptyPostingError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except ModelNotLoadedError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        logger.exception("Unexpected error during analysis")
        raise HTTPException(status_code=500, detail="Internal error while analyzing the job posting.")


@router.post("/analyze/url", response_model=AnalyzeResponse, tags=["analysis"])
def analyze_url(payload: URLAnalysisRequest, db: Session = Depends(get_db)):
    """Optional advanced feature: fetch a public job posting URL and analyze it."""
    try:
        extracted = fetch_job_posting_text(payload.url)
    except URLFetchError as e:
        raise HTTPException(status_code=422, detail=str(e))

    job_request = JobPostingRequest(title=extracted["title"], description=extracted["description"])
    try:
        return analyze_job_posting(job_request, db)
    except EmptyPostingError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except ModelNotLoadedError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/predictions", response_model=list[PredictionHistoryItem], tags=["history"])
def get_predictions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_predictions(db, limit=limit, offset=offset)


@router.get("/predictions/{prediction_id}", response_model=PredictionDetail, tags=["history"])
def get_prediction(prediction_id: str, db: Session = Depends(get_db)):
    detail = get_prediction_detail(db, prediction_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    return detail


@router.delete("/predictions/{prediction_id}", status_code=204, tags=["history"])
def remove_prediction(prediction_id: str, db: Session = Depends(get_db)):
    deleted = delete_prediction(db, prediction_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    return None
