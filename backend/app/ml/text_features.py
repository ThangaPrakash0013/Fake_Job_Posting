"""
Shared feature-engineering logic for the Fake Job Posting Detection System.

This module is the SINGLE SOURCE OF TRUTH for:
  1. Text cleaning / normalization
  2. Rule-based "signal" feature extraction (URLs, money language, urgency, etc.)

It is imported by BOTH:
  - ml/feature_engineering/build_features.py   (offline training)
  - backend/app/services/inference.py          (live API requests)

Keeping this logic in one place guarantees that a job posting is featurized
identically at train time and at inference time (no train/serve skew).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import unescape
from typing import Dict, List

# --------------------------------------------------------------------------
# Ordered list of engineered "signal" feature names.
# ORDER MATTERS: the model is trained on a matrix whose columns follow this
# exact order, and inference must produce features in the same order.
# --------------------------------------------------------------------------
SIGNAL_FEATURE_NAMES: List[str] = [
    "desc_length",
    "title_length",
    "num_urls",
    "num_emails",
    "num_phone_numbers",
    "caps_ratio",
    "exclamation_count",
    "punctuation_ratio",
    "num_suspicious_keywords",
    "has_salary_range",
    "salary_unrealistic",
    "urgency_language",
    "payment_request_language",
    "work_from_home_claim",
    "no_experience_pattern",
    "guaranteed_income_language",
    "credential_harvesting_language",
    "missing_company_profile",
    "missing_company_logo",
    "missing_requirements",
    "missing_benefits",
    "has_screening_questions",
    "generic_email_domain",
    "excessive_punctuation_run",
    "short_description_flag",
]

# --------------------------------------------------------------------------
# Keyword banks used for rule-based signal detection.
# These were curated by inspecting fraudulent vs. legitimate postings during
# EDA (see ml/eda_outputs/eda_summary.md).
# --------------------------------------------------------------------------
URGENCY_PHRASES = [
    "immediate start", "urgent", "urgently hiring", "act now", "apply now",
    "limited spots", "limited positions", "hiring immediately", "start today",
    "don't wait", "don't miss", "act fast", "only a few", "asap",
    "immediate hire", "start immediately",
]

PAYMENT_REQUEST_PHRASES = [
    "processing fee", "registration fee", "training fee", "starter kit",
    "send money", "wire transfer", "western union", "money gram",
    "moneygram", "pay for training", "purchase equipment", "activation fee",
    "background check fee", "deposit required", "upfront payment",
    "pay to apply", "application fee", "buy the kit",
]

WFH_PHRASES = [
    "work from home", "work-from-home", "remote position", "no office",
    "work at home", "home based", "home-based", "telecommute",
    "flexible hours from home",
]

NO_EXPERIENCE_PHRASES = [
    "no experience required", "no experience needed", "no experience necessary",
    "entry level, no experience", "training provided, no experience",
    "anyone can apply", "no skills required", "no qualifications required",
]

GUARANTEED_INCOME_PHRASES = [
    "guaranteed income", "guaranteed salary", "make $", "earn $",
    "$$$", "earn up to", "guaranteed pay", "easy money", "get rich",
    "unlimited earning", "earn extra cash", "weekly pay guaranteed",
    "guaranteed weekly", "guaranteed daily",
]

CREDENTIAL_HARVEST_PHRASES = [
    "social security number", "ssn", "bank account number", "routing number",
    "credit card number", "date of birth and ssn", "send your bank details",
    "confirm your bank", "verify your identity by sending",
    "scan of your passport", "copy of your id and bank",
]

GENERIC_SUSPICIOUS_KEYWORDS = (
    URGENCY_PHRASES + PAYMENT_REQUEST_PHRASES + NO_EXPERIENCE_PHRASES
    + GUARANTEED_INCOME_PHRASES + CREDENTIAL_HARVEST_PHRASES
    + ["click here", "reply to this email with", "no interview necessary",
       "no interview required", "hire on the spot", "cash only"]
)

URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(
    r"(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}"
)
HTML_TAG_RE = re.compile(r"<[^>]+>")
NON_ALPHA_RE = re.compile(r"[^a-zA-Z\s]")
MULTI_SPACE_RE = re.compile(r"\s+")
REPEATED_PUNCT_RE = re.compile(r"([!?$])\1{1,}")

FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "aol.com",
    "mail.com", "icloud.com", "gmx.com", "protonmail.com",
}

UNREALISTIC_SALARY_RE = re.compile(
    r"\$\s?\d{3,}\s?(-|to)\s?\$?\d{3,}\s?/?\s?(day|week|hour|hr)", re.IGNORECASE
)


def strip_html(text: str) -> str:
    """Remove HTML tags but keep the underlying text content."""
    if not text:
        return ""
    text = unescape(text)
    text = HTML_TAG_RE.sub(" ", text)
    return text


def clean_text(text: str) -> str:
    """
    Normalize free text for TF-IDF vectorization:
    lowercase, strip HTML, remove non-alpha characters, collapse whitespace.
    NOTE: this is used only for the TF-IDF branch of the pipeline. Rule-based
    signal extraction runs on the *raw* (HTML-stripped, un-lowercased) text so
    that signals like ALL CAPS ratio and exact phrase matches remain accurate.
    """
    if not isinstance(text, str) or not text:
        return ""
    text = strip_html(text)
    text = text.lower()
    text = NON_ALPHA_RE.sub(" ", text)
    text = MULTI_SPACE_RE.sub(" ", text).strip()
    return text


@dataclass
class JobPostingInput:
    """Normalized representation of a job posting used across the system."""
    title: str = ""
    company_profile: str = ""
    description: str = ""
    requirements: str = ""
    benefits: str = ""
    location: str = ""
    department: str = ""
    salary_range: str = ""
    employment_type: str = ""
    required_experience: str = ""
    required_education: str = ""
    industry: str = ""
    function: str = ""
    telecommuting: int = 0
    has_company_logo: int = 0
    has_questions: int = 0
    contact_email: str = ""

    def combined_raw_text(self) -> str:
        """All free-text fields concatenated (HTML stripped), used for
        rule-based signal extraction (URLs, emails, urgency language, etc.)"""
        parts = [
            self.title, self.company_profile, self.description,
            self.requirements, self.benefits,
        ]
        return "\n".join(strip_html(p) for p in parts if p)

    def combined_clean_text(self) -> str:
        """All text fields (+ categorical metadata) cleaned for TF-IDF."""
        parts = [
            self.title, self.company_profile, self.description,
            self.requirements, self.benefits, self.employment_type,
            self.required_experience, self.required_education,
            self.industry, self.function,
        ]
        raw = " ".join(p for p in parts if isinstance(p, str) and p)
        return clean_text(raw)


def _count_phrase_hits(text_lower: str, phrases: List[str]) -> int:
    return sum(1 for p in phrases if p in text_lower)


def extract_signal_features(job: JobPostingInput) -> Dict[str, float]:
    """
    Extract the ordered rule-based "signal" features for one job posting.
    Returns a dict keyed by SIGNAL_FEATURE_NAMES (order-safe via the caller
    reading `[features[name] for name in SIGNAL_FEATURE_NAMES]`).
    """
    raw_text = job.combined_raw_text()
    text_lower = raw_text.lower()
    desc = job.description or ""
    title = job.title or ""

    urls = URL_RE.findall(raw_text)
    emails = EMAIL_RE.findall(raw_text)
    # phone numbers: require at least 7 digits in the match to avoid false positives
    phone_candidates = PHONE_RE.findall(raw_text)
    digits_only_matches = re.findall(r"(?:\d[\s.-]?){7,}", raw_text)
    num_phones = len(digits_only_matches)

    letters = [c for c in raw_text if c.isalpha()]
    caps_letters = [c for c in letters if c.isupper()]
    caps_ratio = (len(caps_letters) / len(letters)) if letters else 0.0

    punctuation_chars = [c for c in raw_text if c in "!?$%*"]
    punctuation_ratio = (len(punctuation_chars) / len(raw_text)) if raw_text else 0.0
    exclamation_count = raw_text.count("!")

    num_suspicious = _count_phrase_hits(text_lower, GENERIC_SUSPICIOUS_KEYWORDS)

    salary_range = (job.salary_range or "").strip()
    has_salary_range = 1 if salary_range else 0
    salary_unrealistic = 1 if UNREALISTIC_SALARY_RE.search(text_lower) or (
        has_salary_range and _looks_unrealistic_salary(salary_range)
    ) else 0

    urgency = 1 if _count_phrase_hits(text_lower, URGENCY_PHRASES) > 0 else 0
    payment_request = 1 if _count_phrase_hits(text_lower, PAYMENT_REQUEST_PHRASES) > 0 else 0
    wfh_claim = 1 if _count_phrase_hits(text_lower, WFH_PHRASES) > 0 else 0
    no_experience = 1 if _count_phrase_hits(text_lower, NO_EXPERIENCE_PHRASES) > 0 else 0
    guaranteed_income = 1 if _count_phrase_hits(text_lower, GUARANTEED_INCOME_PHRASES) > 0 else 0
    credential_harvest = 1 if _count_phrase_hits(text_lower, CREDENTIAL_HARVEST_PHRASES) > 0 else 0

    missing_company_profile = 1 if not (job.company_profile or "").strip() else 0
    missing_logo = 1 if not job.has_company_logo else 0
    missing_requirements = 1 if not (job.requirements or "").strip() else 0
    missing_benefits = 1 if not (job.benefits or "").strip() else 0
    has_screening_questions = 1 if job.has_questions else 0

    generic_email_domain = 0
    contact_emails = emails + ([job.contact_email] if job.contact_email else [])
    for e in contact_emails:
        domain = e.split("@")[-1].lower().strip()
        if domain in FREE_EMAIL_DOMAINS:
            generic_email_domain = 1
            break

    excessive_punct_run = 1 if REPEATED_PUNCT_RE.search(raw_text) else 0
    short_desc_flag = 1 if len(desc.strip()) < 80 else 0

    features = {
        "desc_length": float(len(desc)),
        "title_length": float(len(title)),
        "num_urls": float(len(urls)),
        "num_emails": float(len(emails)),
        "num_phone_numbers": float(num_phones),
        "caps_ratio": float(round(caps_ratio, 4)),
        "exclamation_count": float(exclamation_count),
        "punctuation_ratio": float(round(punctuation_ratio, 4)),
        "num_suspicious_keywords": float(num_suspicious),
        "has_salary_range": float(has_salary_range),
        "salary_unrealistic": float(salary_unrealistic),
        "urgency_language": float(urgency),
        "payment_request_language": float(payment_request),
        "work_from_home_claim": float(wfh_claim),
        "no_experience_pattern": float(no_experience),
        "guaranteed_income_language": float(guaranteed_income),
        "credential_harvesting_language": float(credential_harvest),
        "missing_company_profile": float(missing_company_profile),
        "missing_company_logo": float(missing_logo),
        "missing_requirements": float(missing_requirements),
        "missing_benefits": float(missing_benefits),
        "has_screening_questions": float(has_screening_questions),
        "generic_email_domain": float(generic_email_domain),
        "excessive_punctuation_run": float(excessive_punct_run),
        "short_description_flag": float(short_desc_flag),
    }
    return features


def _looks_unrealistic_salary(salary_range: str) -> bool:
    """Heuristic: flags salary ranges that are absurdly wide or absurdly high
    for an annual figure (common in scam postings that overpromise)."""
    nums = re.findall(r"\d+", salary_range.replace(",", ""))
    if len(nums) < 2:
        return False
    try:
        lo, hi = int(nums[0]), int(nums[1])
    except ValueError:
        return False
    if lo == 0:
        return False
    ratio = hi / max(lo, 1)
    if ratio >= 15:
        return True
    if hi > 500000:
        return True
    return False


def ordered_signal_vector(features: Dict[str, float]) -> List[float]:
    """Return signal features as a list in the canonical SIGNAL_FEATURE_NAMES order."""
    return [features[name] for name in SIGNAL_FEATURE_NAMES]
