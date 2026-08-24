"""
Unit tests for the ML components: rule-based feature extraction, the risk
scoring engine, and the end-to-end inference engine (using the real trained
artifacts).
"""
import os
import sys

import numpy as np
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKEND_DIR = os.path.join(REPO_ROOT, "backend")
sys.path.insert(0, BACKEND_DIR)

from app.ml.text_features import (  # noqa: E402
    JobPostingInput, SIGNAL_FEATURE_NAMES, clean_text, extract_signal_features,
)
from app.ml.risk_engine import compute_risk  # noqa: E402


# --------------------------------------------------------------------
# Text cleaning / feature extraction
# --------------------------------------------------------------------

def test_clean_text_strips_html_and_lowercases():
    dirty = "<p>Hello <b>World</b>!!! Visit http://example.com</p>"
    cleaned = clean_text(dirty)
    assert "<" not in cleaned
    assert cleaned == cleaned.lower()


def test_clean_text_handles_empty_and_none():
    assert clean_text("") == ""
    assert clean_text(None) == ""


def test_extract_signal_features_returns_all_expected_keys():
    job = JobPostingInput(title="Engineer", description="A normal job description.")
    feats = extract_signal_features(job)
    assert set(feats.keys()) == set(SIGNAL_FEATURE_NAMES)
    assert all(isinstance(v, float) for v in feats.values())


def test_extract_signal_features_detects_payment_request():
    job = JobPostingInput(title="Job", description="Please send a $50 registration fee to apply.")
    feats = extract_signal_features(job)
    assert feats["payment_request_language"] == 1.0


def test_extract_signal_features_detects_urgency_language():
    job = JobPostingInput(title="Job", description="Apply now! Limited spots, hiring immediately.")
    feats = extract_signal_features(job)
    assert feats["urgency_language"] == 1.0


def test_extract_signal_features_no_false_positive_on_clean_posting():
    job = JobPostingInput(
        title="Software Engineer",
        description="We build reliable distributed systems and value collaboration.",
        company_profile="Founded in 2010, we are a leading fintech company.",
        requirements="5 years of experience with Python.",
        benefits="Health insurance and 401k.",
        has_company_logo=1,
        has_questions=1,
    )
    feats = extract_signal_features(job)
    assert feats["payment_request_language"] == 0.0
    assert feats["credential_harvesting_language"] == 0.0
    assert feats["guaranteed_income_language"] == 0.0
    assert feats["missing_company_profile"] == 0.0


def test_extract_signal_features_empty_posting_does_not_crash():
    job = JobPostingInput()
    feats = extract_signal_features(job)
    assert feats["desc_length"] == 0.0
    assert feats["missing_company_profile"] == 1.0


def test_extract_signal_features_unicode_input():
    job = JobPostingInput(title="Ing\u00e9nieur", description="R\u00e9mun\u00e9ration attractive \ud83d\ude80 %%%!!!")
    feats = extract_signal_features(job)  # should not raise
    assert feats["desc_length"] > 0


# --------------------------------------------------------------------
# Risk scoring engine
# --------------------------------------------------------------------

def _blank_signals():
    return {name: 0.0 for name in SIGNAL_FEATURE_NAMES}


def test_risk_engine_low_probability_gives_low_risk():
    result = compute_risk(0.02, _blank_signals())
    assert result.risk_level == "LOW"
    assert result.prediction == "Legitimate"
    assert result.risk_score < 30


def test_risk_engine_high_probability_gives_high_risk():
    result = compute_risk(0.95, _blank_signals())
    assert result.risk_level in ("HIGH", "CRITICAL")
    assert result.prediction == "Likely Fraudulent"


def test_risk_engine_critical_signals_boost_score():
    signals = _blank_signals()
    plain = compute_risk(0.40, signals)

    signals_with_flags = _blank_signals()
    signals_with_flags["payment_request_language"] = 1.0
    signals_with_flags["credential_harvesting_language"] = 1.0
    boosted = compute_risk(0.40, signals_with_flags)

    assert boosted.risk_score > plain.risk_score


def test_risk_engine_score_always_within_bounds():
    signals = _blank_signals()
    signals["payment_request_language"] = 1.0
    signals["credential_harvesting_language"] = 1.0
    signals["guaranteed_income_language"] = 1.0
    result = compute_risk(0.99, signals)
    assert 0 <= result.risk_score <= 100


def test_risk_engine_confidence_reflects_distance_from_boundary():
    result_high = compute_risk(0.98, _blank_signals())
    result_low_conf = compute_risk(0.55, _blank_signals())
    assert result_high.confidence > result_low_conf.confidence


@pytest.mark.parametrize("prob,expected_level", [
    (0.0, "LOW"), (0.10, "LOW"), (0.50, "MEDIUM"), (0.70, "HIGH"), (0.95, "CRITICAL"),
])
def test_risk_buckets(prob, expected_level):
    result = compute_risk(prob, _blank_signals())
    assert result.risk_level == expected_level


# --------------------------------------------------------------------
# End-to-end inference engine (loads the REAL trained model artifacts)
# --------------------------------------------------------------------

@pytest.fixture(scope="module")
def engine():
    from app.ml.inference import InferenceEngine
    e = InferenceEngine()
    e.load(os.path.join(BACKEND_DIR, "app", "ml", "artifacts"))
    return e


def test_inference_engine_loads_successfully(engine):
    assert engine.loaded is True
    assert engine.model is not None


def test_inference_engine_predicts_probability_in_range(engine):
    job = JobPostingInput(title="Test", description="A generic job description for testing.")
    result = engine.predict(job)
    assert 0.0 <= result.fraud_probability <= 1.0


def test_inference_engine_flags_obvious_scam_higher_than_legit_posting(engine):
    scam = JobPostingInput(
        title="URGENT Work From Home",
        description="Earn $5000/week guaranteed! No experience needed! Send a $50 fee to start immediately!",
    )
    legit = JobPostingInput(
        title="Software Engineer",
        description="We are hiring a software engineer with 3+ years of experience in distributed systems.",
        company_profile="A 200-person Series C startup building developer tools.",
        has_company_logo=1, has_questions=1,
    )
    scam_result = engine.predict(scam)
    legit_result = engine.predict(legit)
    assert scam_result.fraud_probability > legit_result.fraud_probability


def test_inference_engine_contribution_vector_matches_feature_count(engine):
    job = JobPostingInput(title="Test", description="Testing contribution vector shape.")
    result = engine.predict(job)
    if result.contribution_vector is not None:
        assert len(result.contribution_vector) == len(result.all_feature_names)
