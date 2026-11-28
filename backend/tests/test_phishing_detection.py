"""
Comprehensive Unit & Integration Tests (Phase 10)

Tests:
- URL feature extraction (legitimate, IP host, @ symbol, shortener, long URL, unusual pattern)
- FastAPI endpoints (/api/health, /api/scan, /api/qr-scan, /api/history, /api/dashboard, /api/model-metrics)
- Input validation (empty input, invalid URL, forbidden javascript: scheme)
- SQLite database persistence
- QR code extraction & analysis
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
import qrcode
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database.db import Base, get_db
from backend.app.main import app
from backend.ml.feature_extraction import extract_url_features, normalize_url


@pytest.fixture()
def client(tmp_path: Path):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_scans.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_feature_extraction_cases():
    legit = extract_url_features("https://www.github.com/fastapi/fastapi")
    assert legit["has_https"] == 1
    assert legit["has_ip"] == 0
    assert legit["is_shortener"] == 0

    ip_url = extract_url_features("http://192.168.10.45/admin/login.php?user=verify")
    assert ip_url["has_ip"] == 1
    assert ip_url["has_https"] == 0
    assert ip_url["suspicious_keyword_count"] >= 2

    at_url = extract_url_features("https://google.com@evil-site.tk/login")
    assert at_url["has_at_symbol"] == 1

    shortener = extract_url_features("http://bit.ly/3xVerifyAccount")
    assert shortener["is_shortener"] == 1

    long_url = extract_url_features("https://example.com/" + "a" * 120)
    assert long_url["url_length"] > 100

    unusual = extract_url_features("http://xn--pple-43d.com/login//verify%20%20%20")
    assert unusual["has_unusual_pattern"] == 1

    assert normalize_url("HTTPS://Example.COM:443/") == "https://example.com"


def test_health_and_metrics_endpoints(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["model_loaded"] is True
    assert data["database_connected"] is True

    metrics_res = client.get("/api/model-metrics")
    assert metrics_res.status_code == 200
    assert "models" in metrics_res.json()


def test_scan_validation_errors(client: TestClient):
    empty_res = client.post("/api/scan", json={"url": "   "})
    assert empty_res.status_code == 422

    invalid_res = client.post("/api/scan", json={"url": "not_a_valid_domain"})
    assert invalid_res.status_code == 422

    xss_res = client.post("/api/scan", json={"url": "javascript:alert(1)"})
    assert xss_res.status_code == 422


def test_scan_workflow_and_history_persistence(client: TestClient):
    legit_res = client.post("/api/scan", json={"url": "https://www.wikipedia.org/wiki/Phishing"})
    assert legit_res.status_code == 200
    legit_data = legit_res.json()
    assert legit_data["prediction"] in ("Legitimate", "Potential Phishing")
    assert 0.0 <= legit_data["phishing_probability"] <= 1.0
    assert "disclaimer" in legit_data

    phish_res = client.post(
        "/api/scan",
        json={"url": "http://192.168.1.50/paypal/webscr/login/verify-account"},
    )
    assert phish_res.status_code == 200
    phish_data = phish_res.json()
    assert phish_data["risk_level"] in ("Low", "Medium", "High")

    history_res = client.get("/api/history")
    assert history_res.status_code == 200
    history = history_res.json()
    assert len(history) == 2

    detail_res = client.get(f"/api/history/{history[0]['id']}")
    assert detail_res.status_code == 200
    assert "feature_analysis" in detail_res.json()

    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    assert dash_res.json()["total_scans"] == 2


def test_qr_scan_endpoint(client: TestClient):
    img = qrcode.make("http://paypa1-verify-login.example.xyz/signin")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    res = client.post(
        "/api/qr-scan",
        files={"file": ("test_qr.png", buf.getvalue(), "image/png")},
    )
    assert res.status_code == 200
    data = res.json()
    assert "paypa1-verify-login.example.xyz" in data["normalized_url"]
    assert "QR" in data["detection_source"]
