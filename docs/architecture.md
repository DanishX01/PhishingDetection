# System Architecture & Design Diagrams

## 1. High-Level System Architecture

```mermaid
flowchart LR
    U[User Browser - React + Vite] -->|HTTPS / REST JSON| API[FastAPI Backend]
    API -->|Validate & Normalize| VAL[Pydantic & URL Normalizer]
    VAL --> TI[Threat Intel Cache - OpenPhish & PhishTank]
    VAL --> FE[URL Feature Extractor - 18 Lexical Features]
    FE --> ML[Joblib ML Model - Random Forest / DT / LR]
    TI --> AGG[Risk & XAI Aggregator]
    ML --> AGG
    AGG -->|Persist Scan| DB[(SQLite via SQLAlchemy)]
    AGG -->|JSON Verdict + Reasons| U
    U -->|Upload QR Image| QR[OpenCV QR Decoder]
    QR -->|Extracted URL| VAL
```

## 2. Data Flow Diagram (DFD Level 1)

```mermaid
flowchart TD
    User((User)) -->|1. Enter URL or Upload QR| Frontend[React UI]
    Frontend -->|2. POST /api/scan or /api/qr-scan| Backend[FastAPI Router]
    Backend -->|3a. Decode QR if image| QRService[OpenCV QR Service]
    Backend -->|3b. Normalize URL| URLUtils[URL Normalizer]
    URLUtils -->|4a. Check Known Feeds| ThreatIntel[(OpenPhish & PhishTank Cache)]
    URLUtils -->|4b. Extract 18 Features| FeatureExt[Feature Extraction]
    FeatureExt -->|5. Predict Probability| MLModel[Saved Joblib Classifier]
    ThreatIntel -->|6. Combine Signals & Generate XAI| ScannerSvc[Scanner Service]
    MLModel -->|6. Combine Signals & Generate XAI| ScannerSvc
    ScannerSvc -->|7. Insert Record| SQLite[(SQLite scans table)]
    ScannerSvc -->|8. Return ScanResponse| Frontend
```

## 3. Use Case Diagram

```mermaid
flowchart LR
    User((End User))
    Admin((Student / Evaluator))

    User --> UC1[Scan Website URL]
    User --> UC2[Scan QR Code Image]
    User --> UC3[View Explainable AI Reasons]
    User --> UC4[Browse Scan History]
    User --> UC5[View Security Dashboard]

    Admin --> UC6[Import CSV / Fetch Public Datasets]
    Admin --> UC7[Train & Compare ML Models]
    Admin --> UC8[Inspect Model Evaluation Metrics]
```

## 4. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    SCANS {
        int id PK
        string url
        string normalized_url
        string prediction
        float phishing_probability
        string risk_level
        string detection_source
        datetime scan_timestamp
        text details_json
    }
```
