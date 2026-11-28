"""
Dataset Collection & Preprocessing Script (Phase 2)

Supports:
1. Importing a local CSV dataset (e.g., UCI PhiUSIIL Phishing URL Dataset).
2. Fetching live public URLs from OpenPhish (phishing) and Tranco (legitimate).
3. Graceful fallback to a clearly documented demonstration dataset if feeds are unreachable.

Internal Label Convention:
- 0 = Legitimate
- 1 = Potential Phishing
"""

from __future__ import annotations

import argparse
import io
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pandas as pd

from backend.ml.feature_extraction import get_registered_domain, normalize_url

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"
SAMPLE_CSV_PATH = DATASET_DIR / "sample_phishing_dataset.csv"
PROCESSED_CSV_PATH = DATASET_DIR / "processed_dataset.csv"

OPENPHISH_URL = "https://openphish.com/feed.txt"
TRANCO_ZIP_URL = "https://tranco-list.eu/top-1m.csv.zip"


def is_valid_url_record(url: str) -> bool:
    """Validate that a string is a non-empty, parseable HTTP/HTTPS URL with a host."""
    if not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned or len(cleaned) > 2048 or " " in cleaned:
        return False
    normalized = normalize_url(cleaned)
    parsed = urlparse(normalized)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc) and "." in parsed.netloc or (
        parsed.scheme in ("http", "https") and bool(parsed.hostname)
    )


def fetch_public_feeds(limit_per_class: int = 500) -> pd.DataFrame | None:
    """
    Attempt to download real phishing URLs from OpenPhish and legitimate domains from Tranco.
    Returns a DataFrame with columns ['url', 'label'] or None if unavailable.
    """
    phishing_urls: list[str] = []
    legit_urls: list[str] = []

    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            print(f"[INFO] Fetching OpenPhish feed from {OPENPHISH_URL}...")
            resp_phish = client.get(OPENPHISH_URL)
            resp_phish.raise_for_status()
            lines = [line.strip() for line in resp_phish.text.splitlines() if line.strip()]
            phishing_urls = lines[:limit_per_class]
            print(f"[INFO] Fetched {len(phishing_urls)} phishing URLs from OpenPhish.")

            print(f"[INFO] Fetching Tranco top-1M list from {TRANCO_ZIP_URL}...")
            resp_tranco = client.get(TRANCO_ZIP_URL)
            resp_tranco.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(resp_tranco.content)) as zf:
                csv_name = zf.namelist()[0]
                with zf.open(csv_name) as f:
                    for idx, raw_line in enumerate(f):
                        if idx >= limit_per_class:
                            break
                        parts = raw_line.decode("utf-8", errors="ignore").strip().split(",")
                        if len(parts) >= 2 and parts[1]:
                            domain = parts[1].strip()
                            legit_urls.append(f"https://{domain}/")
            print(f"[INFO] Fetched {len(legit_urls)} legitimate URLs from Tranco.")
    except Exception as exc:
        print(f"[WARNING] Could not fetch public feeds automatically: {exc}")
        print_manual_download_instructions()
        return None

    if not phishing_urls or not legit_urls:
        print("[WARNING] One or more public feeds returned empty data.")
        print_manual_download_instructions()
        return None

    df_phish = pd.DataFrame({"url": phishing_urls, "label": 1})
    df_legit = pd.DataFrame({"url": legit_urls, "label": 0})
    return pd.concat([df_phish, df_legit], ignore_index=True)


def load_csv_dataset(csv_path: Path, invert_labels: bool = False) -> pd.DataFrame:
    """
    Load a CSV dataset and normalize its columns to ['url', 'label'].
    Supports common column names like 'url'/'URL' and 'label'/'status'/'target'.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    df = pd.read_csv(csv_path)
    col_map = {c.lower().strip(): c for c in df.columns}

    url_col = col_map.get("url") or col_map.get("website") or col_map.get("domain")
    label_col = (
        col_map.get("label")
        or col_map.get("status")
        or col_map.get("target")
        or col_map.get("result")
        or col_map.get("phishing")
    )

    if not url_col or not label_col:
        raise ValueError(
            f"CSV must contain URL and label columns. Found columns: {list(df.columns)}"
        )

    out = pd.DataFrame()
    out["url"] = df[url_col].astype(str).str.strip()

    raw_labels = df[label_col]
    if raw_labels.dtype == object:
        mapped = (
            raw_labels.astype(str)
            .str.strip()
            .str.lower()
            .map(
                {
                    "1": 1,
                    "phishing": 1,
                    "malicious": 1,
                    "bad": 1,
                    "true": 1,
                    "0": 0,
                    "legitimate": 0,
                    "benign": 0,
                    "good": 0,
                    "safe": 0,
                    "false": 0,
                }
            )
        )
        out["label"] = mapped
    else:
        out["label"] = pd.to_numeric(raw_labels, errors="coerce")

    if invert_labels:
        out["label"] = out["label"].map({1: 0, 0: 1})

    return out


def clean_and_preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean raw URL dataset:
    - Drop missing/invalid URLs and invalid labels.
    - Normalize URLs and drop duplicate normalized URLs.
    - Attach 'registered_domain' for domain-leakage-free train/test splitting.
    """
    initial_count = len(df)
    df = df.dropna(subset=["url", "label"]).copy()
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    df = df[df["url"].apply(is_valid_url_record)].copy()
    df["normalized_url"] = df["url"].apply(normalize_url)
    df = df[df["normalized_url"] != ""].copy()

    df = df.drop_duplicates(subset=["normalized_url"], keep="first").reset_index(drop=True)
    df["registered_domain"] = df["normalized_url"].apply(get_registered_domain)
    df = df[df["registered_domain"] != ""].reset_index(drop=True)

    print(
        f"[INFO] Cleaned dataset: {initial_count} raw rows -> {len(df)} valid unique rows "
        f"(Legitimate: {(df['label'] == 0).sum()}, Phishing: {(df['label'] == 1).sum()})."
    )
    return df[["url", "normalized_url", "registered_domain", "label"]]


def print_manual_download_instructions() -> None:
    """Print clear instructions for manually downloading public datasets."""
    print(
        """
------------------------------------------------------------------------
MANUAL DATASET DOWNLOAD INSTRUCTIONS
------------------------------------------------------------------------
1. UCI PhiUSIIL Phishing URL Dataset:
   - Visit: https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset
   - Download the CSV and save it to: backend/dataset/phiusiil.csv
   - Note: In PhiUSIIL, label=1 is legitimate and label=0 is phishing,
     so run: python -m backend.ml.prepare_dataset --csv backend/dataset/phiusiil.csv --invert-labels

2. OpenPhish Feed:
   - Visit: https://openphish.com/feed.txt
   - Save URLs as a CSV with columns: url,label (label=1).

3. Tranco Top Domains:
   - Visit: https://tranco-list.eu/
   - Download top-1m.csv and prefix domains with https:// (label=0).
------------------------------------------------------------------------
"""
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare phishing URL dataset.")
    parser.add_argument("--csv", type=str, default=None, help="Path to local CSV dataset.")
    parser.add_argument(
        "--invert-labels",
        action="store_true",
        help="Invert 0/1 labels (needed for UCI PhiUSIIL where 1=legitimate, 0=phishing).",
    )
    parser.add_argument(
        "--fetch-public",
        action="store_true",
        help="Attempt to fetch live URLs from OpenPhish and Tranco.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Max URLs per class when fetching public feeds.",
    )
    args = parser.parse_args()

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    raw_df: pd.DataFrame | None = None

    if args.csv:
        print(f"[INFO] Loading local CSV dataset: {args.csv}")
        raw_df = load_csv_dataset(Path(args.csv), invert_labels=args.invert_labels)
    elif args.fetch_public:
        raw_df = fetch_public_feeds(limit_per_class=args.limit)

    if raw_df is None:
        if not SAMPLE_CSV_PATH.exists():
            raise FileNotFoundError(
                f"Fallback demonstration dataset not found at {SAMPLE_CSV_PATH}"
            )
        print(f"[INFO] Using fallback demonstration dataset: {SAMPLE_CSV_PATH}")
        raw_df = load_csv_dataset(SAMPLE_CSV_PATH)

    processed = clean_and_preprocess(raw_df)
    processed.to_csv(PROCESSED_CSV_PATH, index=False)
    print(f"[SUCCESS] Saved processed dataset to {PROCESSED_CSV_PATH}")


if __name__ == "__main__":
    main()
