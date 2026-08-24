"""
Risk Scoring Engine
====================
Converts a raw ML fraud probability + rule-based signal features into a
final 0-100 risk score, a risk level bucket, and a recommendation.

METHODOLOGY (documented per project requirement #12):
-------------------------------------------------------
The final score is NOT simply `round(fraud_probability * 100)`. It is a
hybrid of:

  1. BASE SCORE = fraud_probability * 100
     The calibrated model probability is the primary driver, since it
     already incorporates both the TF-IDF text signal and all 25
     engineered rule-based features (trained end-to-end on 15,787
     real EMSCAD job postings — see ml/training/train.py).

  2. CRITICAL-SIGNAL SAFETY NET (+0 to +15 points)
     A small number of rule-based signals are near-certain fraud
     indicators on their own (explicit payment requests, credential
     harvesting, guaranteed-income language). EDA (see
     ml/eda_outputs/eda_summary.md) showed these are rare in the
     training data, meaning the model may under-weight them for
     never-seen phrasing. When 1+ of these fire, a bounded bonus is
     added so a single high-confidence red flag can't be diluted to a
     "LOW" risk score by an otherwise bland posting.
        +8 points per critical signal present, capped at +15 total.

  3. REASSURANCE DAMPENER (-0 to -8 points)
     When strong legitimacy indicators are present (verified company
     logo AND a populated company profile AND screening questions
     enabled), a small bounded reduction is applied, reflecting that
     EMSCAD postings with all three are fraudulent at a much lower
     rate (see ml/eda_outputs/signal_lift_table.csv).
        -8 points if all three legitimacy indicators are present.

  Final score = clip(BASE + CRITICAL_BONUS - REASSURANCE_DAMPENER, 0, 100)

RISK BUCKETS:
    0-29   LOW        -> prediction label "Legitimate"
    30-59  MEDIUM      -> prediction label "Suspicious"
    60-79  HIGH        -> prediction label "Likely Fraudulent"
    80-100 CRITICAL     -> prediction label "Likely Fraudulent"

CONFIDENCE:
    confidence = max(fraud_probability, 1 - fraud_probability)
    i.e. how far the model's estimate sits from the 50/50 decision
    boundary, regardless of which class it leans toward.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

CRITICAL_SIGNALS = [
    "payment_request_language",
    "credential_harvesting_language",
    "guaranteed_income_language",
]
CRITICAL_BONUS_PER_SIGNAL = 8
CRITICAL_BONUS_CAP = 15

REASSURANCE_SIGNALS_REQUIRED = ["missing_company_logo", "missing_company_profile", "has_screening_questions"]
REASSURANCE_DAMPENER = 8


@dataclass
class RiskResult:
    risk_score: int
    risk_level: str
    prediction: str
    confidence: float
    recommendation: str


def _risk_level(score: int) -> str:
    if score >= 80:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


def _prediction_label(level: str) -> str:
    return {
        "LOW": "Legitimate",
        "MEDIUM": "Suspicious",
        "HIGH": "Likely Fraudulent",
        "CRITICAL": "Likely Fraudulent",
    }[level]


def _recommendation(level: str, signal_features: Dict[str, float]) -> str:
    if level == "CRITICAL":
        return (
            "High-confidence fraud indicators detected. Do not send money, banking details, "
            "or identity documents. Avoid clicking links or downloading attachments from this "
            "posting, and consider reporting it to the job board where you found it."
        )
    if level == "HIGH":
        return (
            "Multiple suspicious patterns detected. Do not provide payment or sensitive "
            "personal information. Verify the company independently (official website, "
            "LinkedIn, phone number) before proceeding."
        )
    if level == "MEDIUM":
        return (
            "Some patterns in this posting are worth double-checking. Verify the company's "
            "identity and legitimacy independently before sharing personal information or "
            "agreeing to any payment."
        )
    return (
        "No strong fraud indicators were detected. As with any job application, avoid sharing "
        "sensitive financial details until an offer is confirmed through verified channels."
    )


def compute_risk(fraud_probability: float, signal_features: Dict[str, float]) -> RiskResult:
    base_score = fraud_probability * 100.0

    critical_hits = sum(1 for s in CRITICAL_SIGNALS if signal_features.get(s, 0) >= 1)
    critical_bonus = min(critical_hits * CRITICAL_BONUS_PER_SIGNAL, CRITICAL_BONUS_CAP)

    reassurance_present = all(
        signal_features.get(s, 0) == (0 if s.startswith("missing_") else 1)
        for s in REASSURANCE_SIGNALS_REQUIRED
    )
    dampener = REASSURANCE_DAMPENER if reassurance_present else 0

    raw_score = base_score + critical_bonus - dampener
    final_score = int(round(max(0.0, min(100.0, raw_score))))

    level = _risk_level(final_score)
    prediction = _prediction_label(level)
    confidence = max(fraud_probability, 1 - fraud_probability)
    recommendation = _recommendation(level, signal_features)

    return RiskResult(
        risk_score=final_score,
        risk_level=level,
        prediction=prediction,
        confidence=round(confidence, 4),
        recommendation=recommendation,
    )
