"""
Machine Learning Prediction & Explainability Module (Phases 4 & 9)

Loads the saved Joblib model artifact and runs predictions using the exact same
URL feature extraction pipeline used during training.
Provides human-readable explanations and per-feature contributions.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from backend.ml.feature_extraction import (
    FEATURE_DESCRIPTIONS,
    FEATURE_NAMES,
    extract_url_features,
)

SAVED_MODELS_DIR = Path(__file__).resolve().parent.parent / "saved_models"
MODEL_ARTIFACT_PATH = SAVED_MODELS_DIR / "best_phishing_model.joblib"
METRICS_REPORT_PATH = SAVED_MODELS_DIR / "model_metrics.json"


@lru_cache(maxsize=1)
def load_model_artifact() -> dict[str, Any]:
    """Load the trained model artifact from disk (cached in memory)."""
    if not MODEL_ARTIFACT_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found at {MODEL_ARTIFACT_PATH}. "
            "Run `python -m backend.ml.train_model` first."
        )
    return joblib.load(MODEL_ARTIFACT_PATH)


def load_metrics_report() -> dict[str, Any] | None:
    """Load the saved model evaluation metrics JSON if available."""
    if not METRICS_REPORT_PATH.exists():
        return None
    return json.loads(METRICS_REPORT_PATH.read_text(encoding="utf-8"))


def classify_risk_level(probability: float) -> str:
    """Map phishing probability [0.0, 1.0] to Low, Medium, or High risk."""
    if probability >= 0.70:
        return "High"
    if probability >= 0.40:
        return "Medium"
    return "Low"


def build_feature_explanations(
    features: dict[str, Any],
    feature_importances: dict[str, float],
    baseline: dict[str, dict[str, float]],
) -> tuple[list[str], list[dict[str, Any]]]:
    """
    Generate:
    1. Human-readable reasons why the URL was flagged or considered low-risk.
    2. Top contributing features with their extracted values, model importance, and risk signal.
    """
    reasons: list[str] = []

    if features["has_ip"]:
        reasons.append("Uses a raw IP address instead of a registered domain name.")
    if features["has_at_symbol"]:
        reasons.append("Contains an '@' symbol, which can obscure the actual destination host.")
    if not features["has_https"]:
        reasons.append("Does not use HTTPS encryption (uses plain HTTP).")
    if features["is_shortener"]:
        reasons.append("Uses a URL shortening service that hides the final destination.")
    if features["suspicious_keyword_count"] > 0:
        reasons.append(
            f"Contains {features['suspicious_keyword_count']} phishing-associated keyword(s) "
            "(such as login, verify, update, or account)."
        )
    if features["has_unusual_pattern"]:
        reasons.append(
            "Exhibits unusual URL structure (punycode, double slashes in path, heavy hex encoding, or non-standard port)."
        )
    if features["num_subdomains"] >= 3:
        reasons.append(
            f"Has {features['num_subdomains']} subdomain levels, which is common in deceptive lookalike URLs."
        )
    if features["url_length"] > 75:
        reasons.append(f"Unusually long URL ({features['url_length']} characters).")
    if features["hyphen_in_domain"]:
        reasons.append("Domain name contains hyphens, often used in brand-impersonation domains.")
    if features["digit_ratio"] > 0.15:
        reasons.append("High proportion of numeric digits in the URL.")

    if not reasons:
        reasons.append(
            "No common lexical phishing indicators (IP host, '@' symbol, URL shortener, or suspicious keywords) were detected."
        )

    # Rank top features by model importance and deviation from legitimate baseline
    feature_analysis: list[dict[str, Any]] = []
    for name in FEATURE_NAMES:
        val = float(features[name])
        imp = float(feature_importances.get(name, 0.0))
        base = baseline.get(name, {"mean": 0.0, "std": 1.0})
        std = max(float(base.get("std", 1.0)), 0.01)
        z_score = (val - float(base.get("mean", 0.0))) / std

        # For has_https, 0 is riskier than 1
        if name == "has_https":
            risk_signal = "Elevated Risk" if val == 0 else "Normal"
        elif name in (
            "has_ip",
            "has_at_symbol",
            "is_shortener",
            "has_unusual_pattern",
            "hyphen_in_domain",
        ):
            risk_signal = "Elevated Risk" if val >= 1 else "Normal"
        else:
            risk_signal = "Elevated Risk" if z_score > 1.0 else "Normal"

        feature_analysis.append(
            {
                "feature": name,
                "description": FEATURE_DESCRIPTIONS.get(name, name),
                "value": features[name],
                "importance": round(imp, 4),
                "risk_signal": risk_signal,
            }
        )

    feature_analysis.sort(key=lambda item: item["importance"], reverse=True)
    return reasons, feature_analysis


def predict_url(url: str) -> dict[str, Any]:
    """Run feature extraction and ML inference on a single URL."""
    artifact = load_model_artifact()
    model = artifact["model"]
    model_name = artifact["model_name"]
    feature_importances = artifact.get("feature_importances", {})
    baseline = artifact.get("legitimate_baseline", {})

    features = extract_url_features(url)
    vector = np.array([[float(features[name]) for name in FEATURE_NAMES]], dtype=np.float64)

    if hasattr(model, "predict_proba"):
        phishing_prob = float(model.predict_proba(vector)[0][1])
    else:
        pred = int(model.predict(vector)[0])
        phishing_prob = 0.85 if pred == 1 else 0.15

    phishing_prob = round(phishing_prob, 4)
    prediction = "Potential Phishing" if phishing_prob >= 0.50 else "Legitimate"
    risk_level = classify_risk_level(phishing_prob)

    reasons, feature_analysis = build_feature_explanations(
        features, feature_importances, baseline
    )

    return {
        "model_name": model_name,
        "prediction": prediction,
        "phishing_probability": phishing_prob,
        "risk_level": risk_level,
        "features": features,
        "reasons": reasons,
        "feature_analysis": feature_analysis,
    }
