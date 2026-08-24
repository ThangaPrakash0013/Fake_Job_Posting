"""
Inference engine.

Loads the trained model + TF-IDF vectorizer + signal scaler + explainability
weights ONCE at application startup (see app/main.py lifespan handler) and
reuses them for every request — the model is never retrained or reloaded
per-request.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

import joblib
import numpy as np
import scipy.sparse as sp

from app.core.config import get_settings
from app.ml.text_features import (
    JobPostingInput, SIGNAL_FEATURE_NAMES, extract_signal_features,
)

logger = logging.getLogger(__name__)


class ModelNotLoadedError(RuntimeError):
    pass


@dataclass
class PredictionResult:
    fraud_probability: float
    model_name: str
    model_version: str
    signal_features: dict
    contribution_vector: Optional[np.ndarray]  # dense contribution per feature, or None
    all_feature_names: Optional[List[str]]


class InferenceEngine:
    """Holds all loaded ML artifacts and exposes a single `predict()` method."""

    def __init__(self):
        self.vectorizer = None
        self.scaler = None
        self.model = None
        self.model_meta: dict = {}
        self.explain_weights: Optional[np.ndarray] = None
        self.explain_baseline: Optional[np.ndarray] = None
        self.explain_intercept: Optional[float] = None
        self.all_feature_names: Optional[List[str]] = None
        self.loaded = False

    def load(self, artifacts_dir: str) -> None:
        logger.info("Loading ML artifacts from %s", artifacts_dir)

        def p(name):
            return os.path.join(artifacts_dir, name)

        required = ["best_model.joblib", "tfidf_vectorizer.joblib", "signal_scaler.joblib"]
        for fname in required:
            if not os.path.exists(p(fname)):
                raise FileNotFoundError(
                    f"Required ML artifact '{fname}' not found in {artifacts_dir}. "
                    f"Run the training pipeline first: "
                    f"python3 ml/preprocessing/preprocess.py && "
                    f"python3 ml/feature_engineering/build_features.py && "
                    f"python3 ml/training/train.py && python3 ml/evaluation/evaluate.py"
                )

        self.model = joblib.load(p("best_model.joblib"))
        self.vectorizer = joblib.load(p("tfidf_vectorizer.joblib"))
        self.scaler = joblib.load(p("signal_scaler.joblib"))

        if os.path.exists(p("model_metadata.json")):
            with open(p("model_metadata.json")) as f:
                self.model_meta = json.load(f)

        # Optional explainability artifacts (only present for linear models)
        if os.path.exists(p("explainability_weights.joblib")):
            self.explain_weights = joblib.load(p("explainability_weights.joblib"))
            self.explain_baseline = joblib.load(p("explainability_baseline.joblib"))
            self.explain_intercept = joblib.load(p("explainability_intercept.joblib"))
            with open(p("all_feature_names.json")) as f:
                self.all_feature_names = json.load(f)
            logger.info("Loaded explainability weights (%d features)", len(self.explain_weights))
        else:
            logger.warning("No explainability weights found — falling back to rule-based-only explanations.")

        self.loaded = True
        logger.info(
            "ML artifacts loaded successfully. model=%s version=%s",
            self.model_meta.get("selected_model"), self.model_meta.get("model_version"),
        )

    def _build_feature_vector(self, job: JobPostingInput) -> Tuple[sp.csr_matrix, dict]:
        clean_text = job.combined_clean_text()
        tfidf_vec = self.vectorizer.transform([clean_text])

        signal_feats = extract_signal_features(job)
        signal_vec = np.array([[signal_feats[name] for name in SIGNAL_FEATURE_NAMES]], dtype=float)
        signal_vec_scaled = self.scaler.transform(signal_vec)

        combined = sp.hstack([tfidf_vec, sp.csr_matrix(signal_vec_scaled)]).tocsr()
        return combined, signal_feats

    def predict(self, job: JobPostingInput) -> PredictionResult:
        if not self.loaded:
            raise ModelNotLoadedError("Inference engine has not loaded model artifacts yet.")

        combined_vec, signal_feats = self._build_feature_vector(job)

        if hasattr(self.model, "predict_proba"):
            proba = float(self.model.predict_proba(combined_vec)[0, 1])
        else:
            score = float(self.model.decision_function(combined_vec)[0])
            proba = 1.0 / (1.0 + np.exp(-score))  # logistic squashing fallback

        contribution_vector = None
        if self.explain_weights is not None:
            x_dense = np.asarray(combined_vec.todense()).ravel()
            # Exact SHAP value for a linear decision function:
            # contribution_i = w_i * (x_i - baseline_i)
            contribution_vector = self.explain_weights * (x_dense - self.explain_baseline)

        return PredictionResult(
            fraud_probability=proba,
            model_name=self.model_meta.get("selected_model", type(self.model).__name__),
            model_version=self.model_meta.get("model_version", "unknown"),
            signal_features=signal_feats,
            contribution_vector=contribution_vector,
            all_feature_names=self.all_feature_names,
        )


_engine: Optional[InferenceEngine] = None


def load_engine() -> InferenceEngine:
    global _engine
    settings = get_settings()
    engine = InferenceEngine()
    engine.load(settings.ML_ARTIFACTS_DIR)
    _engine = engine
    return engine


def get_engine() -> InferenceEngine:
    if _engine is None or not _engine.loaded:
        raise ModelNotLoadedError(
            "Model artifacts are not loaded. This usually means the backend "
            "failed to start correctly, or ml/training/train.py has not been run yet."
        )
    return _engine
