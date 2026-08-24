# Scanline — Real-Time Fake Job Posting Detection System

Scanline is an end-to-end, production-style application that analyzes job
postings in real time and returns a fraud risk score, a plain-language
explanation, and a recommendation — built on a machine learning model
trained on the EMSCAD employment scam archive, a FastAPI backend, a
PostgreSQL database, and a React dashboard.

This is not a notebook or a static demo: every prediction is generated live
by a trained model running behind a real API.

<p>
  <img alt="risk score 100, critical" src="https://img.shields.io/badge/example%20scan-100%2F100%20CRITICAL-c73333">
  <img alt="test accuracy" src="https://img.shields.io/badge/test%20accuracy-98.78%25-1e9e64">
  <img alt="fraud recall" src="https://img.shields.io/badge/fraud%20recall-84.2%25-2657eb">
</p>

---

## Table of contents

1. [Overview](#1-overview)
2. [Problem statement](#2-problem-statement)
3. [Features](#3-features)
4. [Architecture](#4-architecture)
5. [Technology stack](#5-technology-stack)
6. [Dataset](#6-dataset)
7. [NLP pipeline](#7-nlp-pipeline)
8. [Machine learning models](#8-machine-learning-models)
9. [Evaluation metrics](#9-evaluation-metrics)
10. [Risk scoring methodology](#10-risk-scoring-methodology)
11. [API documentation](#11-api-documentation)
12. [Database schema](#12-database-schema)
13. [Installation](#13-installation)
14. [Local development (without Docker)](#14-local-development-without-docker)
15. [Docker setup](#15-docker-setup)
16. [Testing](#16-testing)
17. [Security](#17-security)
18. [Limitations](#18-limitations)
19. [Future improvements](#19-future-improvements)

---

## 1. Overview

A user pastes a job posting (or a public job URL, or fills in structured
fields), and within about a second gets back:

- A prediction (**Legitimate** / **Suspicious** / **Likely Fraudulent**)
- A fraud probability and model confidence
- A 0–100 risk score with a LOW / MEDIUM / HIGH / CRITICAL tier
- A ranked, plain-language list of the specific signals that drove the score
- A clear recommendation for what to do next

Every past scan is saved to PostgreSQL and browsable in a history view.

## 2. Problem statement

Fake job postings are used to harvest personal data, extract "registration"
or "training" fees, or recruit unwitting participants in money-laundering
schemes ("money mule" scams). They're easy to miss because scammers
increasingly write professionally and mimic legitimate postings. Scanline
gives job seekers a fast, evidence-based second opinion.

## 3. Features

- **Real-time analysis** — paste text, fill structured fields, or submit a public URL
- **Dynamic ML inference** — every score is computed live by a trained scikit-learn model; nothing is hardcoded
- **Explainable output** — each prediction ships with the specific contributing signals, derived from the linear model's exact per-feature contribution plus rule-based indicators
- **Documented risk engine** — a transparent, bounded scoring formula (not just `probability × 100`)
- **Prediction history** — every analysis is persisted to PostgreSQL and browsable/deletable
- **Safe URL fetching** — SSRF-protected fetcher for the optional "analyze from URL" feature (blocks private/loopback/link-local IP ranges, enforces size and timeout limits)
- **Full test suite** — unit and integration tests for the feature pipeline, risk engine, and API
- **One-command deployment** — `docker compose up` runs the full stack

## 4. Architecture

```
┌────────────┐      HTTPS/JSON      ┌──────────────┐      SQL      ┌────────────┐
│   React    │ ───────────────────▶ │   FastAPI    │ ────────────▶ │ PostgreSQL │
│  frontend  │ ◀─────────────────── │   backend    │ ◀───────────  │            │
└────────────┘                      └──────┬───────┘               └────────────┘
                                            │
                                            ▼
                                   ┌─────────────────┐
                                   │  Inference layer │
                                   │  (shared feature  │
                                   │  extraction +     │
                                   │  trained model +  │
                                   │  risk engine +     │
                                   │  explainability)   │
                                   └─────────────────┘
```

The **same** feature-extraction module (`backend/app/ml/text_features.py`)
is imported by both the offline training pipeline (`ml/`) and the live API
(`backend/app/services/analysis_service.py`), so a posting is featurized
identically whether it's part of a training run or a live request — this
is the key mechanism that prevents train/serve skew.

```
fake-job-detector/
├── frontend/                 React + Vite + Tailwind dashboard
│   └── src/{components,pages,services}
├── backend/                  FastAPI application
│   └── app/{api,core,database,ml,models,schemas,services}
├── ml/                       Offline training pipeline
│   ├── data/                 raw dataset + processed splits
│   ├── preprocessing/        cleaning, dedup, stratified split
│   ├── feature_engineering/  TF-IDF + engineered signal features
│   ├── training/             4-model comparison + selection
│   ├── evaluation/           held-out metrics, plots, explainability
│   ├── notebooks/            EDA script
│   ├── eda_outputs/          EDA plots + summary
│   └── models/artifacts/     trained model + vectorizer + metadata
├── tests/                    pytest suite (backend + ml)
├── docker-compose.yml
└── README.md
```

## 5. Technology stack

| Layer | Technology |
|---|---|
| ML | Python, pandas, scikit-learn, XGBoost (compared, not selected), NumPy, SciPy |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2.0, PostgreSQL 16 |
| Frontend | React 19, Vite, Tailwind CSS v4, React Router, Axios, lucide-react |
| Testing | pytest, pytest-asyncio, httpx |
| Deployment | Docker, Docker Compose, nginx |

## 6. Dataset

**EMSCAD** (Employment Scam Archival Dataset) — 17,880 real job postings
labeled legitimate/fraudulent, contributed to academic fraud-detection
research. After removing exact and content duplicates, **15,787 postings**
remain, split 70/15/15 (stratified) into train/validation/test.

| Split | Total | Legitimate | Fraudulent | Fraud % |
|---|---|---|---|---|
| Train | 11,050 | 10,579 | 471 | 4.26% |
| Validation | 2,368 | 2,267 | 101 | 4.27% |
| Test | 2,369 | 2,268 | 101 | 4.26% |

The dataset is placed at `ml/data/fake_job_postings.csv`. Full EDA — class
balance, missing values, text-length distributions, and the fraud-rate lift
of every engineered signal — is in `ml/eda_outputs/eda_summary.md`, with
supporting plots in the same folder.

**Key EDA finding used to design the risk engine:** signals like
guaranteed-income language, a missing company profile, and a missing
company logo showed a large fraud-rate lift (up to ~9x) in this dataset,
while generic-email-domain and payment-request phrasing showed much less —
because EMSCAD's fraud is dominated by deceptive recruiting (fake WFH
offers, "no experience needed" lures) rather than classic wire-transfer
scams. The risk engine's rule weights are calibrated against these
empirical lift values rather than assumed.

## 7. NLP pipeline

`backend/app/ml/text_features.py` is the single source of truth for
featurization, used identically at training and inference time:

1. **Text cleaning** — HTML stripped, lowercased, non-alphabetic characters
   removed, whitespace collapsed.
2. **TF-IDF** — unigrams + bigrams over the combined title / company
   profile / description / requirements / benefits / categorical metadata,
   20,000-term vocabulary, `sublinear_tf`, English stop words removed.
3. **25 engineered "signal" features**, extracted with regex/keyword
   matching against curated phrase banks built from EDA: URL/email/phone
   counts, capitalization ratio, punctuation ratio, urgency language,
   payment-request language, work-from-home claims, "no experience
   required" patterns, guaranteed-income language, credential-harvesting
   language, missing company profile/logo/requirements/benefits, generic
   email domain, unrealistic salary ranges, and more.

The two feature sets are concatenated into a single 20,025-dimension
sparse matrix per posting (`ml/feature_engineering/build_features.py`).
The TF-IDF vectorizer and the `StandardScaler` for signal features are fit
**only on the training split** to avoid leakage.

## 8. Machine learning models

Four models were trained on identical features and compared on the
**validation** split:

| Model | Accuracy | Precision | Recall | F1 | PR-AUC |
|---|---|---|---|---|---|
| **Linear SVM (selected)** | 98.52% | 92.3% | 71.3% | 80.5% | 0.892 |
| XGBoost | 97.85% | 78.4% | 68.3% | 73.0% | 0.818 |
| Random Forest | 97.38% | 89.8% | 43.6% | 58.7% | 0.759 |
| Logistic Regression | 96.16% | 52.9% | 90.1% | 66.7% | 0.800 |

Selection uses a documented composite score:

```
composite_score = 0.40 × PR-AUC + 0.30 × Recall(fraud) + 0.30 × F1(fraud)
```

Recall and PR-AUC are weighted heavily because **missing a fraudulent
posting (false negative) is the costlier failure mode** for a job seeker
than a legitimate posting receiving extra scrutiny. Linear SVM (calibrated
with Platt scaling for probability output via `CalibratedClassifierCV`)
won this comparison. Full per-model numbers are in
`ml/models/artifacts/model_comparison.json`.

## 9. Evaluation metrics

Final numbers on the **held-out test set** (2,369 postings, untouched
during training or model selection):

| Metric | Value |
|---|---|
| Accuracy | 98.78% |
| Precision (fraud) | 86.7% |
| Recall (fraud) | 84.2% |
| F1 (fraud) | 85.4% |
| ROC-AUC | 0.992 |
| PR-AUC | 0.891 |

Confusion matrix (rows = actual, columns = predicted):

|  | Predicted legit | Predicted fraud |
|---|---|---|
| **Actual legit** | 2,255 | 13 |
| **Actual fraud** | 16 | 85 |

Out of 101 fraudulent postings in the test set, 85 were caught (84.2%
recall) with only 13 false alarms out of 2,268 legitimate postings.
Confusion matrix, ROC curve, and PR curve plots are generated by
`ml/evaluation/evaluate.py` into `ml/models/artifacts/`.

## 10. Risk scoring methodology

The 0–100 score is **not** simply `fraud_probability × 100`. It starts from
the calibrated model probability and applies two small, bounded, documented
adjustments (see `backend/app/ml/risk_engine.py`):

1. **Critical-signal safety net**: +8 points for each near-certain fraud
   indicator present (explicit payment requests, credential harvesting,
   guaranteed-income language), capped at +15 total — so one unambiguous
   red flag can't be diluted by an otherwise unremarkable posting.
2. **Reassurance dampener**: −8 points when multiple strong legitimacy
   indicators are all present (company profile, logo, screening questions,
   realistic salary) — reducing over-flagging of well-documented postings.

The adjusted score is clamped to [0, 100] and mapped to a tier:

| Score | Tier | Meaning |
|---|---|---|
| 0–29 | LOW | Legitimate |
| 30–59 | MEDIUM | Suspicious |
| 60–79 | HIGH | Likely fraudulent |
| 80–100 | CRITICAL | Likely fraudulent |

## 11. API documentation

Interactive OpenAPI docs are served at `/docs` (Swagger UI) and `/redoc`
when the backend is running.

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Service + model + database status |
| POST | `/api/analyze` | Analyze a posting (raw text or structured fields) → full result |
| POST | `/api/analyze/url` | Fetch a public job URL, extract content, analyze it |
| GET | `/api/predictions` | List saved predictions (paginated) |
| GET | `/api/predictions/{id}` | Full detail for one saved prediction |
| DELETE | `/api/predictions/{id}` | Delete a saved prediction |

Example response from `POST /api/analyze`:

```json
{
  "prediction_id": "e92f00c9-...",
  "prediction": "Likely Fraudulent",
  "fraud_probability": 0.996,
  "risk_score": 100,
  "risk_level": "CRITICAL",
  "confidence": 0.996,
  "reasons": [
    { "reason": "Uses guaranteed-income or \"get rich quick\" style language", "category": "SALARY", "severity": "critical" },
    { "reason": "Appears to request an upfront payment, fee, or purchase from applicants", "category": "PAYMENT", "severity": "critical" }
  ],
  "recommendation": "High-confidence fraud indicators detected. Do not send money, banking details, or identity documents...",
  "model_name": "linear_svm",
  "model_version": "v20260823_131324",
  "created_at": "2026-08-23T14:04:54Z"
}
```

## 12. Database schema

Three tables in PostgreSQL (`backend/app/models/job_posting.py`):

- **job_postings** — the submitted posting content (title, company, description, location, etc.)
- **predictions** — one row per analysis: prediction, fraud_probability, risk_score, risk_level, model_name, model_version, timestamps, foreign key to job_postings
- **prediction_reasons** — one row per explanation reason: text, category, severity, foreign key to predictions

## 13. Installation

**Prerequisites:** Docker + Docker Compose (recommended), or Python 3.12 +
Node.js 22 + PostgreSQL 16 for a manual setup.

```bash
git clone <this-repo>
cd fake-job-detector
cp .env.example .env
docker compose up --build
```

Then open:
- Frontend: http://localhost:8080
- Backend API docs: http://localhost:8000/docs

The model ships pre-trained (`ml/models/artifacts/`, mirrored into
`backend/app/ml/artifacts/`) — no training step is required to run the app.

## 14. Local development (without Docker)

**Backend:**
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # point DATABASE_URL at your local Postgres, or leave
                        # the sqlite:///./fake_job_detector.db default
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

**Retraining the model** (optional — a trained model is already included):
```bash
pip install -r ml/requirements.txt
python3 ml/preprocessing/preprocess.py
python3 ml/feature_engineering/build_features.py
python3 ml/training/train.py
python3 ml/evaluation/evaluate.py
# then copy ml/models/artifacts/* into backend/app/ml/artifacts/
```

## 15. Docker setup

`docker-compose.yml` defines three services:

- **db** — `postgres:16-alpine`, persisted with a named volume, with a healthcheck the backend waits on
- **backend** — built from `backend/Dockerfile`, connects to `db`, exposes `:8000`
- **frontend** — multi-stage build (`node:22-alpine` → `nginx:alpine`), exposes `:8080`, and nginx proxies `/api/*` to the backend service so the browser never needs cross-origin requests in production

Configure via `.env` (copied from `.env.example`) — Postgres credentials, CORS origins, log level.

## 16. Testing

```bash
pip install -r backend/requirements.txt pytest pytest-asyncio
pytest tests/ -v
```

The suite covers:
- **ML** — feature extraction correctness, signal detection on known fraud/legit patterns, risk engine bucket boundaries and adjustments
- **Backend** — `/health`, `/analyze` with valid/invalid/empty/oversized input, prediction history CRUD, database persistence

All 38 tests pass against the real trained model and a real PostgreSQL instance.

## 17. Security

- Input validation and length limits on every field (Pydantic schemas, `MAX_TEXT_FIELD_LENGTH`, `MAX_REQUEST_BODY_BYTES`)
- **SSRF protection** on the URL-analysis feature: resolves and rejects loopback, private, link-local, and multicast IP ranges before fetching; enforces a fetch timeout and byte-size cap
- No hardcoded secrets — all credentials come from environment variables (`.env`, not committed; only `.env.example` is)
- SQLAlchemy ORM (parameterized queries — no raw SQL string interpolation)
- CORS restricted to configured origins
- Errors return generic messages to clients; details are logged server-side only

## 18. Limitations

- A statistical risk signal, not a verdict — both false positives and false negatives occur (see the confusion matrix above)
- Training data is from the EMSCAD archive (collected through the early 2010s); newer scam patterns may be under-represented
- Cannot verify a company's real-world legal identity or registration status
- URL analysis only reads publicly accessible HTML — it does not bypass logins, paywalls, or robots restrictions, and unreliable extractions fall back to a clear error rather than a guess

## 19. Future improvements

- Periodic retraining pipeline with drift monitoring on incoming traffic
- SHAP-based explanations for non-linear models if the selected model changes
- Browser extension for inline scanning on job boards
- Multi-language support (current model is English-only)
- User accounts to persist history across devices/sessions
