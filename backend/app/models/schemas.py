"""Pydantic request and response schemas with strict input validation."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


class ScanRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048, description="Website URL to analyze")

    @field_validator("url")
    @classmethod
    def validate_url_input(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("URL cannot be empty.")
        if any(ch.isspace() for ch in cleaned):
            raise ValueError("URL must not contain whitespace.")

        # Block dangerous non-web schemes
        lower = cleaned.lower()
        for forbidden in ("javascript:", "data:", "vbscript:", "file:"):
            if lower.startswith(forbidden):
                raise ValueError(f"Unsupported URL scheme: {forbidden}")

        candidate = cleaned if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", cleaned) else f"http://{cleaned}"
        parsed = urlparse(candidate)
        if parsed.scheme.lower() not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are supported.")
        if not parsed.hostname or ("." not in parsed.hostname and not _looks_like_ip(parsed.hostname)):
            raise ValueError("Please enter a valid domain name or IP address.")
        return cleaned


def _looks_like_ip(host: str) -> bool:
    import ipaddress

    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


class FeatureAnalysisItem(BaseModel):
    feature: str
    description: str
    value: float | int
    importance: float
    risk_signal: str


class ThreatIntelResult(BaseModel):
    matched: bool
    matched_sources: list[str]
    feed_status: dict[str, str]
    note: str


class ScanResponse(BaseModel):
    id: int
    url: str
    normalized_url: str
    prediction: str
    phishing_probability: float
    risk_level: str
    detection_source: str
    model_name: str
    scan_timestamp: datetime
    reasons: list[str]
    recommendations: list[str]
    threat_intel: ThreatIntelResult
    feature_analysis: list[FeatureAnalysisItem]
    features: dict[str, Any]
    disclaimer: str


class HistoryItem(BaseModel):
    id: int
    url: str
    normalized_url: str
    prediction: str
    phishing_probability: float
    risk_level: str
    detection_source: str
    scan_timestamp: datetime


class DashboardStatsResponse(BaseModel):
    total_scans: int
    phishing_detections: int
    legitimate_classifications: int
    risk_distribution: dict[str, int]
    recent_scans: list[HistoryItem]
    daily_activity: list[dict[str, Any]]


class HealthResponse(BaseModel):
    status: str
    app_name: str
    model_loaded: bool
    database_connected: bool
