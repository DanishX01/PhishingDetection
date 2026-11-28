"""
Threat Intelligence Service (Module 3)

Checks normalized URLs against public phishing feeds (OpenPhish and PhishTank).
- Caches feed entries in memory with a configurable TTL.
- Handles unavailable or rate-limited feeds gracefully without crashing or faking matches.
- Clearly distinguishes a known threat-feed match from an ML prediction.
- Never treats a missing feed match as proof that a URL is safe.
"""

from __future__ import annotations

import csv
import io
import time
from typing import Any

import httpx

from backend.app.config import get_settings
from backend.ml.feature_extraction import normalize_url


class ThreatIntelCache:
    """In-memory TTL cache for OpenPhish and PhishTank normalized URL sets."""

    def __init__(self) -> None:
        self.openphish_urls: set[str] = set()
        self.phishtank_urls: set[str] = set()
        self.last_refresh: float = 0.0
        self.openphish_status: str = "not_loaded"
        self.phishtank_status: str = "not_loaded"

    def is_expired(self, ttl_seconds: int) -> bool:
        return (time.time() - self.last_refresh) > ttl_seconds


_CACHE = ThreatIntelCache()


def refresh_threat_feeds(force: bool = False) -> None:
    """Fetch OpenPhish and PhishTank feeds if cache is expired or forced."""
    settings = get_settings()
    if not force and _CACHE.last_refresh > 0 and not _CACHE.is_expired(settings.threat_cache_ttl_seconds):
        return

    with httpx.Client(timeout=10.0, follow_redirects=True) as client:
        # 1. OpenPhish (plain text list of URLs)
        try:
            resp = client.get(settings.openphish_feed_url)
            resp.raise_for_status()
            urls = {
                normalize_url(line)
                for line in resp.text.splitlines()
                if line.strip()
            }
            urls.discard("")
            _CACHE.openphish_urls = urls
            _CACHE.openphish_status = f"online ({len(urls)} URLs cached)"
        except Exception as exc:
            _CACHE.openphish_status = (
                f"cached ({len(_CACHE.openphish_urls)} URLs)"
                if _CACHE.openphish_urls
                else f"unavailable ({type(exc).__name__})"
            )

        # 2. PhishTank (CSV with 'url' column)
        try:
            resp = client.get(settings.phishtank_feed_url)
            resp.raise_for_status()
            reader = csv.DictReader(io.StringIO(resp.text))
            urls = set()
            for row in reader:
                raw = (row.get("url") or "").strip()
                if raw:
                    norm = normalize_url(raw)
                    if norm:
                        urls.add(norm)
            _CACHE.phishtank_urls = urls
            _CACHE.phishtank_status = f"online ({len(urls)} URLs cached)"
        except Exception as exc:
            _CACHE.phishtank_status = (
                f"cached ({len(_CACHE.phishtank_urls)} URLs)"
                if _CACHE.phishtank_urls
                else f"unavailable ({type(exc).__name__})"
            )

    _CACHE.last_refresh = time.time()


def check_threat_intelligence(normalized_url: str) -> dict[str, Any]:
    """
    Check a normalized URL against cached OpenPhish and PhishTank feeds.
    Never treats absence from feeds as proof of safety.
    """
    refresh_threat_feeds(force=False)

    matched_sources: list[str] = []
    if normalized_url in _CACHE.openphish_urls:
        matched_sources.append("OpenPhish")
    if normalized_url in _CACHE.phishtank_urls:
        matched_sources.append("PhishTank")

    matched = len(matched_sources) > 0
    if matched:
        note = (
            f"Exact URL match found in known phishing feed(s): {', '.join(matched_sources)}."
        )
    else:
        note = (
            "No exact match found in currently loaded threat intelligence feeds. "
            "Note: Absence from public feeds does NOT prove a website is safe, as new phishing URLs appear continuously."
        )

    return {
        "matched": matched,
        "matched_sources": matched_sources,
        "feed_status": {
            "OpenPhish": _CACHE.openphish_status,
            "PhishTank": _CACHE.phishtank_status,
        },
        "note": note,
    }
