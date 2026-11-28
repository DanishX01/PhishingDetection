"""
Core URL Scanner Orchestration Service

Combines:
1. URL normalization
2. Threat intelligence lookup (OpenPhish / PhishTank)
3. Machine Learning prediction & feature-level explanations
4. Security recommendations & non-guarantee disclaimer
5. SQLite scan history persistence
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.app.models.scan import ScanRecord
from backend.app.services.threat_intel import check_threat_intelligence
from backend.ml.feature_extraction import normalize_url
from backend.ml.predict import predict_url

SAFETY_DISCLAIMER = (
    "Disclaimer: No automated detection system can guarantee that a website is 100% safe. "
    "Always verify the domain name carefully and avoid entering passwords or financial details on unexpected links."
)


def generate_recommendations(
    risk_level: str,
    threat_matched: bool,
    features: dict[str, Any],
) -> list[str]:
    """Generate actionable, beginner-friendly cybersecurity recommendations."""
    recs: list[str] = []

    if threat_matched or risk_level == "High":
        recs.append("Do NOT visit this URL or enter any login credentials, OTPs, or payment details.")
        recs.append("If you received this link via email or SMS, report and delete the message.")
    elif risk_level == "Medium":
        recs.append("Exercise caution: verify the official domain independently via a search engine or bookmark.")
        recs.append("Do not submit sensitive personal or banking information unless you are certain of the site's authenticity.")
    else:
        recs.append("Even though this URL appears low-risk, always check the address bar for spelling errors before logging in.")

    if not features.get("has_https", 1):
        recs.append("This URL uses unencrypted HTTP. Avoid transmitting passwords or private data over HTTP.")
    if features.get("is_shortener", 0):
        recs.append("Shortened URLs hide the true destination. Expand and inspect the target domain before clicking.")
    if features.get("has_ip", 0):
        recs.append("Legitimate public services rarely ask users to log in via a raw IP address.")
    if features.get("has_at_symbol", 0):
        recs.append("Avoid URLs containing '@', as browsers ignore everything before '@' and navigate to the host after it.")

    return recs


def analyze_and_record_url(raw_url: str, db: Session, input_channel: str = "URL") -> dict[str, Any]:
    """Run full phishing analysis on a URL and persist the scan in SQLite."""
    normalized = normalize_url(raw_url)

    # 1. Threat Intelligence lookup
    threat_intel = check_threat_intelligence(normalized)

    # 2. Machine Learning prediction
    ml_result = predict_url(normalized)

    # 3. Combine Threat Intelligence and ML cleanly without hiding the source
    if threat_intel["matched"]:
        prediction = "Potential Phishing"
        phishing_probability = max(float(ml_result["phishing_probability"]), 0.98)
        risk_level = "High"
        sources = ", ".join(threat_intel["matched_sources"])
        detection_source = f"Threat Intelligence ({sources}) + ML ({ml_result['model_name']})"
        reasons = [
            f"Known phishing match found in {sources}.",
            *ml_result["reasons"],
        ]
    else:
        prediction = ml_result["prediction"]
        phishing_probability = ml_result["phishing_probability"]
        risk_level = ml_result["risk_level"]
        detection_source = f"ML Model ({ml_result['model_name']})"
        if input_channel == "QR":
            detection_source = f"QR -> {detection_source}"
        reasons = ml_result["reasons"]

    recommendations = generate_recommendations(
        risk_level=risk_level,
        threat_matched=threat_intel["matched"],
        features=ml_result["features"],
    )

    details_payload = {
        "model_name": ml_result["model_name"],
        "reasons": reasons,
        "recommendations": recommendations,
        "threat_intel": threat_intel,
        "feature_analysis": ml_result["feature_analysis"],
        "features": ml_result["features"],
    }

    record = ScanRecord(
        url=raw_url,
        normalized_url=normalized,
        prediction=prediction,
        phishing_probability=round(float(phishing_probability), 4),
        risk_level=risk_level,
        detection_source=detection_source,
        scan_timestamp=datetime.now(timezone.utc),
        details_json=json.dumps(details_payload),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "url": record.url,
        "normalized_url": record.normalized_url,
        "prediction": record.prediction,
        "phishing_probability": record.phishing_probability,
        "risk_level": record.risk_level,
        "detection_source": record.detection_source,
        "model_name": ml_result["model_name"],
        "scan_timestamp": record.scan_timestamp,
        "reasons": reasons,
        "recommendations": recommendations,
        "threat_intel": threat_intel,
        "feature_analysis": ml_result["feature_analysis"],
        "features": ml_result["features"],
        "disclaimer": SAFETY_DISCLAIMER,
    }
