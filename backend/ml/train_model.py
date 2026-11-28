"""
Machine Learning Model Training & Evaluation Script (Phase 4)

Trains and compares:
1. Random Forest Classifier
2. Decision Tree Classifier
3. Logistic Regression (with StandardScaler pipeline)

Key safeguards:
- Uses GroupShuffleSplit by `registered_domain` to prevent domain leakage between train & test.
- Evaluates with Accuracy, Precision, Recall, F1-Score, ROC-AUC, and Confusion Matrix.
- Saves the best-performing model (by F1-score, tie-broken by ROC-AUC) using Joblib,
  along with evaluation metrics and feature importances for Explainable AI.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from backend.ml.feature_extraction import FEATURE_NAMES, extract_features_vector
from backend.ml.prepare_dataset import PROCESSED_CSV_PATH, main as prepare_dataset_main

SAVED_MODELS_DIR = Path(__file__).resolve().parent.parent / "saved_models"
MODEL_ARTIFACT_PATH = SAVED_MODELS_DIR / "best_phishing_model.joblib"
METRICS_REPORT_PATH = SAVED_MODELS_DIR / "model_metrics.json"


def build_feature_matrix(urls: pd.Series) -> np.ndarray:
    """Convert a pandas Series of URLs into a 2D NumPy feature matrix."""
    vectors = [extract_features_vector(url) for url in urls]
    return np.array(vectors, dtype=np.float64)


def get_model_feature_importances(model: Any) -> dict[str, float]:
    """Extract normalized feature importances from tree-based or linear models."""
    estimator = model.named_steps["clf"] if isinstance(model, Pipeline) else model
    if hasattr(estimator, "feature_importances_"):
        raw = np.asarray(estimator.feature_importances_, dtype=float)
    elif hasattr(estimator, "coef_"):
        raw = np.abs(np.asarray(estimator.coef_[0], dtype=float))
    else:
        raw = np.ones(len(FEATURE_NAMES), dtype=float)

    total = float(raw.sum())
    if total > 0:
        normalized = raw / total
    else:
        normalized = np.ones(len(FEATURE_NAMES), dtype=float) / len(FEATURE_NAMES)

    return {
        name: round(float(score), 4)
        for name, score in sorted(
            zip(FEATURE_NAMES, normalized), key=lambda item: item[1], reverse=True
        )
    }


def evaluate_model(
    name: str, model: Any, x_test: np.ndarray, y_test: np.ndarray
) -> dict[str, Any]:
    """Compute real evaluation metrics on the held-out test set."""
    y_pred = model.predict(x_test)
    if hasattr(model, "predict_proba"):
        y_prob = model.predict_proba(x_test)[:, 1]
        roc_auc = float(roc_auc_score(y_test, y_prob))
    else:
        roc_auc = None

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist()
    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4) if roc_auc is not None else None,
        "confusion_matrix": cm,
        "feature_importances": get_model_feature_importances(model),
    }


def train_and_select_best(dataset_path: Path = PROCESSED_CSV_PATH) -> dict[str, Any]:
    """Train Random Forest, Decision Tree, and Logistic Regression, then save the best."""
    if not dataset_path.exists():
        print("[INFO] Processed dataset not found. Running dataset preparation...")
        prepare_dataset_main()

    df = pd.read_csv(dataset_path)
    if len(df) < 20:
        raise ValueError(f"Dataset too small ({len(df)} rows) for training and evaluation.")

    print(f"[INFO] Loaded {len(df)} rows from {dataset_path}")
    X = build_feature_matrix(df["normalized_url"])
    y = df["label"].to_numpy(dtype=int)
    groups = df["registered_domain"].to_numpy()

    # Domain-grouped split to prevent domain leakage between train and test
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups=groups))

    X_train, X_test = X[train_idx], X[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    print(
        f"[INFO] Train size: {len(X_train)} (Phishing: {int(y_train.sum())}), "
        f"Test size: {len(X_test)} (Phishing: {int(y_test.sum())})"
    )

    candidates: dict[str, Any] = {
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=14,
            min_samples_split=3,
            class_weight="balanced",
            random_state=42,
            n_jobs=1,
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=10,
            min_samples_split=4,
            class_weight="balanced",
            random_state=42,
        ),
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    results: list[dict[str, Any]] = []
    trained_models: dict[str, Any] = {}

    for model_name, model in candidates.items():
        print(f"[INFO] Training {model_name}...")
        model.fit(X_train, y_train)
        metrics = evaluate_model(model_name, model, X_test, y_test)
        results.append(metrics)
        trained_models[model_name] = model
        print(
            f"  -> Accuracy={metrics['accuracy']:.4f}, Precision={metrics['precision']:.4f}, "
            f"Recall={metrics['recall']:.4f}, F1={metrics['f1_score']:.4f}, "
            f"ROC-AUC={metrics['roc_auc']}"
        )

    best_result = max(
        results,
        key=lambda r: (r["f1_score"], r["roc_auc"] or 0.0, r["accuracy"]),
    )
    best_name = best_result["model_name"]
    best_model = trained_models[best_name]

    # Compute training feature baseline (mean & std of legitimate class) for XAI explanations
    legit_mask = y_train == 0
    legit_means = X_train[legit_mask].mean(axis=0) if legit_mask.any() else X_train.mean(axis=0)
    legit_stds = X_train[legit_mask].std(axis=0) if legit_mask.any() else X_train.std(axis=0)
    baseline_stats = {
        name: {"mean": round(float(m), 4), "std": round(float(s), 4)}
        for name, m, s in zip(FEATURE_NAMES, legit_means, legit_stds)
    }

    SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": best_model,
        "model_name": best_name,
        "feature_names": FEATURE_NAMES,
        "feature_importances": best_result["feature_importances"],
        "legitimate_baseline": baseline_stats,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_rows": int(len(df)),
    }
    joblib.dump(artifact, MODEL_ARTIFACT_PATH)

    report = {
        "best_model": best_name,
        "trained_at": artifact["trained_at"],
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "split_strategy": "GroupShuffleSplit by registered_domain (no domain leakage)",
        "models": results,
    }
    METRICS_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\n[SUCCESS] Best Model: {best_name} (F1={best_result['f1_score']:.4f})")
    print(f"[SUCCESS] Saved model artifact to {MODEL_ARTIFACT_PATH}")
    print(f"[SUCCESS] Saved evaluation report to {METRICS_REPORT_PATH}")
    return report


if __name__ == "__main__":
    train_and_select_best()
