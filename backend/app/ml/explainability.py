"""
Explainability — turns the raw linear-model contribution vector and the
rule-based signal features into human-readable explanation strings.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

from app.ml.text_features import SIGNAL_FEATURE_NAMES

# Human-readable templates for each engineered rule-based signal.
# Each entry: (fires_when, warning_text, positive_text)
#   fires_when: function(value) -> bool — should this signal be surfaced?
#   warning_text: shown when the signal is a fraud indicator and present
#   positive_text: shown (severity="positive") when signal is a *reassuring*
#                  absence, e.g. "no payment request detected"
SIGNAL_DESCRIPTIONS: Dict[str, dict] = {
    "guaranteed_income_language": {
        "fires_when": lambda v: v >= 1,
        "text": "Uses guaranteed-income or \u201cget rich quick\u201d style language",
        "severity": "critical", "category": "salary",
    },
    "payment_request_language": {
        "fires_when": lambda v: v >= 1,
        "text": "Appears to request an upfront payment, fee, or purchase from applicants",
        "severity": "critical", "category": "payment",
    },
    "credential_harvesting_language": {
        "fires_when": lambda v: v >= 1,
        "text": "Requests sensitive personal or financial information (e.g. SSN, bank details)",
        "severity": "critical", "category": "privacy",
    },
    "missing_company_profile": {
        "fires_when": lambda v: v >= 1,
        "text": "No company profile or background information is provided",
        "severity": "warning", "category": "company",
    },
    "missing_company_logo": {
        "fires_when": lambda v: v >= 1,
        "text": "Posting has no company logo on file",
        "severity": "info", "category": "company",
    },
    "work_from_home_claim": {
        "fires_when": lambda v: v >= 1,
        "text": "Emphasizes work-from-home / remote earning claims",
        "severity": "warning", "category": "structure",
    },
    "no_experience_pattern": {
        "fires_when": lambda v: v >= 1,
        "text": "Claims no experience or qualifications are required for the role",
        "severity": "warning", "category": "requirements",
    },
    "salary_unrealistic": {
        "fires_when": lambda v: v >= 1,
        "text": "Salary range looks unrealistic relative to the role described",
        "severity": "warning", "category": "salary",
    },
    "urgency_language": {
        "fires_when": lambda v: v >= 1,
        "text": "Uses urgency-based language (e.g. \u201capply now\u201d, \u201climited spots\u201d)",
        "severity": "warning", "category": "urgency",
    },
    "short_description_flag": {
        "fires_when": lambda v: v >= 1,
        "text": "Job description is unusually short for a legitimate posting",
        "severity": "info", "category": "structure",
    },
    "generic_email_domain": {
        "fires_when": lambda v: v >= 1,
        "text": "Contact email uses a free/generic email domain rather than a company domain",
        "severity": "warning", "category": "contact",
    },
    "excessive_punctuation_run": {
        "fires_when": lambda v: v >= 1,
        "text": "Contains repeated exclamation points or unusual punctuation patterns",
        "severity": "info", "category": "structure",
    },
    "num_urls": {
        "fires_when": lambda v: v >= 3,
        "text": "Contains an unusually high number of external links",
        "severity": "warning", "category": "links",
    },
    "num_phone_numbers": {
        "fires_when": lambda v: v >= 3,
        "text": "Contains an unusually high number of phone numbers",
        "severity": "info", "category": "contact",
    },
    "caps_ratio": {
        "fires_when": lambda v: v >= 0.30,
        "text": "Excessive use of capital letters detected",
        "severity": "info", "category": "structure",
    },
    "missing_requirements": {
        "fires_when": lambda v: v >= 1,
        "text": "No specific job requirements or qualifications are listed",
        "severity": "info", "category": "requirements",
    },
    "missing_benefits": {
        "fires_when": lambda v: v >= 1,
        "text": "No benefits information is provided",
        "severity": "info", "category": "company",
    },
}

# Positive / reassuring indicators, shown when the corresponding fraud signal
# is clearly ABSENT — mirrors the spec's "✓ No obvious credential harvesting
# detected" style example.
POSITIVE_SIGNAL_TEMPLATES: Dict[str, str] = {
    "credential_harvesting_language": "No credential-harvesting language detected",
    "payment_request_language": "No upfront payment or fee requests detected",
    "guaranteed_income_language": "No unrealistic guaranteed-income claims detected",
    "missing_company_profile": "Company profile information is present",
    "missing_company_logo": "Posting includes a verified company logo",
}


@dataclass
class ExplanationReason:
    reason: str
    severity: str  # info | warning | critical | positive
    category: Optional[str] = None
    score: float = 0.0  # underlying magnitude, used only for internal ranking


def rule_based_reasons(signal_features: Dict[str, float]) -> List[ExplanationReason]:
    """Generate human-readable reasons purely from the rule-based signal features."""
    reasons: List[ExplanationReason] = []
    for name, spec in SIGNAL_DESCRIPTIONS.items():
        value = signal_features.get(name, 0)
        if spec["fires_when"](value):
            reasons.append(ExplanationReason(
                reason=spec["text"], severity=spec["severity"], category=spec["category"],
                score=float(value),
            ))
    return reasons


def positive_reasons(signal_features: Dict[str, float], max_items: int = 3) -> List[ExplanationReason]:
    """Reassuring reasons for signals that are notably absent."""
    out = []
    for name, text in POSITIVE_SIGNAL_TEMPLATES.items():
        if signal_features.get(name, 0) == 0:
            out.append(ExplanationReason(reason=text, severity="positive", category="reassurance"))
        if len(out) >= max_items:
            break
    return out


def top_ml_contributions(
    contribution_vector: Optional[np.ndarray],
    all_feature_names: Optional[List[str]],
    top_k: int = 6,
) -> List[ExplanationReason]:
    """
    Convert the top positive SHAP-equivalent contributions (features pushing
    the prediction toward "fraudulent") into human-readable reasons.
    TF-IDF n-gram features are surfaced as flagged language; engineered
    signal-feature contributions are skipped here (they're already covered
    by rule_based_reasons, which is more precisely worded).
    """
    if contribution_vector is None or all_feature_names is None:
        return []

    signal_name_set = set(SIGNAL_FEATURE_NAMES)
    order = np.argsort(contribution_vector)[::-1]  # descending
    reasons = []
    for idx in order:
        if len(reasons) >= top_k:
            break
        contribution = float(contribution_vector[idx])
        if contribution <= 0.02:  # not meaningfully pushing toward fraud
            break
        name = all_feature_names[idx]
        if name in signal_name_set:
            continue  # already covered by rule_based_reasons
        reasons.append(ExplanationReason(
            reason=f"AI model flagged suspicious language pattern: \u201c{name}\u201d",
            severity="warning", category="ml_signal", score=contribution,
        ))
    return reasons


def build_reasons(
    fraud_probability: float,
    signal_features: Dict[str, float],
    contribution_vector: Optional[np.ndarray],
    all_feature_names: Optional[List[str]],
    max_total: int = 10,
) -> List[ExplanationReason]:
    """Combine rule-based + ML-derived reasons into a single, deduplicated,
    severity-ordered list for display."""
    critical = [r for r in rule_based_reasons(signal_features) if r.severity == "critical"]
    warnings_ = [r for r in rule_based_reasons(signal_features) if r.severity == "warning"]
    infos = [r for r in rule_based_reasons(signal_features) if r.severity == "info"]
    ml_reasons = top_ml_contributions(contribution_vector, all_feature_names, top_k=4)

    ordered = critical + warnings_ + ml_reasons + infos
    seen = set()
    deduped = []
    for r in ordered:
        if r.reason not in seen:
            deduped.append(r)
            seen.add(r.reason)
        if len(deduped) >= max_total:
            break

    # If the posting looks low-risk, add reassuring positive reasons
    if fraud_probability < 0.30:
        for pr in positive_reasons(signal_features, max_items=3):
            if pr.reason not in seen:
                deduped.append(pr)
                seen.add(pr.reason)

    if not deduped:
        deduped.append(ExplanationReason(
            reason="No strong fraud indicators were detected in the provided text",
            severity="positive", category="reassurance",
        ))
    return deduped
