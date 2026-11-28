"""REST API routes for Phishing Detection, QR Scanning, History, and Analytics."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import desc, func, text
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database.db import get_db
from backend.app.models.scan import ScanRecord
from backend.app.models.schemas import (
    DashboardStatsResponse,
    HealthResponse,
    HistoryItem,
    ScanRequest,
    ScanResponse,
)
from backend.app.services.qr_service import extract_url_from_qr_bytes
from backend.app.services.scanner_service import SAFETY_DISCLAIMER, analyze_and_record_url
from backend.ml.predict import load_metrics_report, load_model_artifact

router = APIRouter(prefix="/api", tags=["Phishing Detection API"])


@router.get("/health", response_model=HealthResponse, summary="Health check")
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    model_loaded = False
    try:
        load_model_artifact()
        model_loaded = True
    except Exception:
        model_loaded = False

    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        db_connected = False

    return HealthResponse(
        status="healthy" if (model_loaded and db_connected) else "degraded",
        app_name=settings.app_name,
        model_loaded=model_loaded,
        database_connected=db_connected,
    )


@router.post("/scan", response_model=ScanResponse, summary="Analyze a website URL")
def scan_url(payload: ScanRequest, db: Session = Depends(get_db)) -> ScanResponse:
    try:
        result = analyze_and_record_url(payload.url, db=db, input_channel="URL")
        return ScanResponse(**result)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze URL: {exc}",
        ) from exc


@router.post("/qr-scan", response_model=ScanResponse, summary="Extract URL from QR code and analyze it")
async def scan_qr_code(
    file: UploadFile = File(..., description="QR code image (PNG, JPG, WEBP)"),
    db: Session = Depends(get_db),
) -> ScanResponse:
    contents = await file.read()
    try:
        extracted_text = extract_url_from_qr_bytes(contents)
        validated = ScanRequest(url=extracted_text)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    try:
        result = analyze_and_record_url(validated.url, db=db, input_channel="QR")
        return ScanResponse(**result)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/history", response_model=list[HistoryItem], summary="Retrieve scan history")
def get_scan_history(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[HistoryItem]:
    rows = (
        db.query(ScanRecord)
        .order_by(desc(ScanRecord.scan_timestamp), desc(ScanRecord.id))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        HistoryItem(
            id=row.id,
            url=row.url,
            normalized_url=row.normalized_url,
            prediction=row.prediction,
            phishing_probability=row.phishing_probability,
            risk_level=row.risk_level,
            detection_source=row.detection_source,
            scan_timestamp=row.scan_timestamp,
        )
        for row in rows
    ]


@router.get("/history/{scan_id}", response_model=ScanResponse, summary="Get detailed result for a past scan")
def get_scan_detail(scan_id: int, db: Session = Depends(get_db)) -> ScanResponse:
    row = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan record not found.")

    details = json.loads(row.details_json) if row.details_json else {}
    return ScanResponse(
        id=row.id,
        url=row.url,
        normalized_url=row.normalized_url,
        prediction=row.prediction,
        phishing_probability=row.phishing_probability,
        risk_level=row.risk_level,
        detection_source=row.detection_source,
        model_name=details.get("model_name", "Unknown"),
        scan_timestamp=row.scan_timestamp,
        reasons=details.get("reasons", []),
        recommendations=details.get("recommendations", []),
        threat_intel=details.get(
            "threat_intel",
            {"matched": False, "matched_sources": [], "feed_status": {}, "note": ""},
        ),
        feature_analysis=details.get("feature_analysis", []),
        features=details.get("features", {}),
        disclaimer=SAFETY_DISCLAIMER,
    )


@router.get("/dashboard", response_model=DashboardStatsResponse, summary="Get dashboard statistics")
def get_dashboard_stats(db: Session = Depends(get_db)) -> DashboardStatsResponse:
    total_scans = db.query(func.count(ScanRecord.id)).scalar() or 0
    phishing_detections = (
        db.query(func.count(ScanRecord.id))
        .filter(ScanRecord.prediction == "Potential Phishing")
        .scalar()
        or 0
    )
    legitimate_classifications = (
        db.query(func.count(ScanRecord.id))
        .filter(ScanRecord.prediction == "Legitimate")
        .scalar()
        or 0
    )

    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    grouped_risks = (
        db.query(ScanRecord.risk_level, func.count(ScanRecord.id))
        .group_by(ScanRecord.risk_level)
        .all()
    )
    for level, count in grouped_risks:
        if level in risk_counts:
            risk_counts[level] = count

    recent_rows = (
        db.query(ScanRecord)
        .order_by(desc(ScanRecord.scan_timestamp), desc(ScanRecord.id))
        .limit(8)
        .all()
    )
    recent_scans = [
        HistoryItem(
            id=row.id,
            url=row.url,
            normalized_url=row.normalized_url,
            prediction=row.prediction,
            phishing_probability=row.phishing_probability,
            risk_level=row.risk_level,
            detection_source=row.detection_source,
            scan_timestamp=row.scan_timestamp,
        )
        for row in recent_rows
    ]

    # Daily scan breakdown for charts
    all_rows = db.query(ScanRecord.scan_timestamp, ScanRecord.prediction).all()
    daily_map: dict[str, dict[str, int]] = defaultdict(lambda: {"legitimate": 0, "phishing": 0})
    for ts, pred in all_rows:
        day_key = ts.strftime("%Y-%m-%d")
        if pred == "Potential Phishing":
            daily_map[day_key]["phishing"] += 1
        else:
            daily_map[day_key]["legitimate"] += 1

    daily_activity = [
        {"date": day, "legitimate": counts["legitimate"], "phishing": counts["phishing"]}
        for day, counts in sorted(daily_map.items())
    ][-14:]

    return DashboardStatsResponse(
        total_scans=total_scans,
        phishing_detections=phishing_detections,
        legitimate_classifications=legitimate_classifications,
        risk_distribution=risk_counts,
        recent_scans=recent_scans,
        daily_activity=daily_activity,
    )


@router.get("/model-metrics", summary="Get ML model evaluation metrics")
def get_model_metrics() -> dict[str, Any]:
    report = load_metrics_report()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model evaluation report not found. Train the model first.",
        )
    return report
