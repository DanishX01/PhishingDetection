# REST API Documentation

Base URL: `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`

---

## 1. `GET /api/health`
Returns backend health, model load status, and database connectivity.

**Response (`200 OK`):**
```json
{
  "status": "healthy",
  "app_name": "AI-Based Phishing Website Detection",
  "model_loaded": true,
  "database_connected": true
}
```

## 2. `POST /api/scan`
Validates and normalizes a URL, checks OpenPhish/PhishTank threat feeds, runs the ML classifier, generates Explainable AI reasons and recommendations, and saves the record to SQLite.

**Request Body:**
```json
{
  "url": "http://paypa1-secure-login-verify.example-phish1.com/webscr?cmd=login"
}
```

**Response (`200 OK`):**
Returns `id`, `url`, `normalized_url`, `prediction`, `phishing_probability`, `risk_level`, `detection_source`, `model_name`, `scan_timestamp`, `reasons`, `recommendations`, `threat_intel`, `feature_analysis`, `features`, and `disclaimer`.

## 3. `POST /api/qr-scan`
Accepts a multipart image upload (`file`: PNG, JPG, or WEBP), decodes the QR code using OpenCV without visiting the URL, validates the extracted URL, and runs the full scan pipeline.

## 4. `GET /api/history`
Returns recent scan records from SQLite (`limit` default 50, `offset` default 0).

## 5. `GET /api/history/{scan_id}`
Returns the full saved `ScanResponse` breakdown for a specific historical scan.

## 6. `GET /api/dashboard`
Returns aggregate counts (`total_scans`, `phishing_detections`, `legitimate_classifications`, `risk_distribution`, `recent_scans`, and `daily_activity`).

## 7. `GET /api/model-metrics`
Returns the real evaluation metrics (`accuracy`, `precision`, `recall`, `f1_score`, `roc_auc`, `confusion_matrix`, `feature_importances`) for Random Forest, Decision Tree, and Logistic Regression.
